"""
Enhanced ASR Streaming Service with WebSocket
基于SenseVoice的实时语音识别服务，支持WebSocket接口和时间戳返回

Author: Enhanced by AI Assistant
Features:
- Real-time streaming ASR with timestamps
- WebSocket interface for web clients
- Voice Activity Detection (VAD)
- Modern web UI with real-time visualization
- Session management and error handling
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from urllib.parse import parse_qs
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings

from pysilero import VADIterator
from loguru import logger

import numpy as np
import sys, uuid, json
import soundfile as sf
import io
import time
import asyncio
from datetime import datetime
from typing import Optional, List, Dict, Any


class Config(BaseSettings, cli_parse_args=True, cli_use_class_docs_for_groups=True):
    """Configuration settings for the ASR service"""
    HOST: str = Field("127.0.0.1", description="Host address")
    PORT: int = Field(8000, description="Port number")
    DEBUG: bool = Field(False, description="Debug mode")
    SENSEVOICE_MODEL_PATH: str = Field(
        "iic/SenseVoiceSmall", description="SenseVoice model path"
    )
    DEVICE: str = Field("cpu", description="Device (cpu/cuda)")
    SILEROVAD_VERSION: str = Field("v5", description="SileroVAD version")
    SAMPLERATE: int = Field(16000, description="Audio sample rate")
    CHUNK_DURATION: float = Field(0.1, description="Audio chunk duration (seconds)")
    VAD_MIN_SILENCE_DURATION_MS: int = Field(
        550, description="VAD minimum silence duration (ms)"
    )
    VAD_THRESHOLD: float = Field(0.5, description="VAD threshold")
    MAX_AUDIO_DURATION: float = Field(60.0, description="Maximum audio duration (seconds)")


config = Config()

# Initialize FastAPI app
app = FastAPI(
    title="Enhanced ASR Streaming Service",
    description="Real-time ASR service with WebSocket interface and timestamps",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import SenseVoice after config is loaded
from streaming_sensevoice import StreamingSenseVoice

# Global model instance - loaded on startup
global_sensevoice_model = None

@app.on_event("startup")
async def startup_event():
    """Initialize the SenseVoice model on startup"""
    global global_sensevoice_model
    logger.info(f"Loading SenseVoice model: {config.SENSEVOICE_MODEL_PATH}")
    try:
        StreamingSenseVoice.load_model(
            model=config.SENSEVOICE_MODEL_PATH, 
            device=config.DEVICE
        )
        logger.info("SenseVoice model loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load SenseVoice model: {e}")
        raise


class TranscriptionSegment(BaseModel):
    """Individual transcription segment with timestamps"""
    start_time: float
    end_time: Optional[float] = None
    text: str
    confidence: Optional[float] = None
    is_partial: bool = True


class TranscriptionChunk(BaseModel):
    """Complete transcription chunk data"""
    timestamps: List[int]
    raw_text: str
    final_text: Optional[str] = None
    segments: List[TranscriptionSegment] = []
    spk_id: Optional[int] = None


class TranscriptionResponse(BaseModel):
    """WebSocket response for transcription data"""
    type: str = "transcription"
    session_id: str
    chunk_id: int
    timestamp: float  # Unix timestamp when response was generated
    begin_at: float   # Audio start time
    end_at: Optional[float] = None  # Audio end time
    data: TranscriptionChunk
    is_final: bool = False
    vad_active: bool = False


class VADEvent(BaseModel):
    """Voice Activity Detection event"""
    type: str = "vad"
    is_active: bool
    timestamp: float
    session_id: str


class StatusMessage(BaseModel):
    """Status message for client"""
    type: str = "status"
    level: str  # info, warning, error
    message: str
    timestamp: float
    session_id: str


class SessionInfo(BaseModel):
    """Session information"""
    type: str = "session"
    session_id: str
    status: str  # connected, disconnected, error
    timestamp: float
    config: Optional[Dict[str, Any]] = None


# Active sessions management
active_sessions: Dict[str, Dict] = {}


@app.get("/")
async def serve_client():
    """Serve the enhanced web client"""
    return FileResponse("enhanced_asr_client.html", media_type="text/html")


@app.get("/api/status")
async def get_status():
    """Get service status"""
    return {
        "status": "running",
        "model": config.SENSEVOICE_MODEL_PATH,
        "device": config.DEVICE,
        "active_sessions": len(active_sessions),
        "timestamp": time.time()
    }


@app.websocket("/api/realtime/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Enhanced WebSocket endpoint for real-time ASR"""
    session_id = str(uuid.uuid4())
    
    try:
        await websocket.accept()
        logger.info(f"Session {session_id} connected")
        
        # Parse query parameters
        query_params = parse_qs(websocket.scope.get("query_string", b"").decode())
        chunk_duration = float(query_params.get("chunk_duration", [config.CHUNK_DURATION])[0])
        vad_threshold = float(query_params.get("vad_threshold", [config.VAD_THRESHOLD])[0])
        vad_min_silence_duration_ms = int(
            query_params.get("vad_min_silence_duration_ms", [config.VAD_MIN_SILENCE_DURATION_MS])[0]
        )
        
        # Send session info
        session_info = SessionInfo(
            session_id=session_id,
            status="connected",
            timestamp=time.time(),
            config={
                "chunk_duration": chunk_duration,
                "vad_threshold": vad_threshold,
                "vad_min_silence_duration_ms": vad_min_silence_duration_ms,
                "sample_rate": config.SAMPLERATE
            }
        )
        await websocket.send_text(session_info.model_dump_json())
        
        # Initialize session components
        sensevoice_model = StreamingSenseVoice(
            model=config.SENSEVOICE_MODEL_PATH, 
            device=config.DEVICE
        )
        
        vad_iterator = VADIterator(
            version=config.SILEROVAD_VERSION,
            threshold=vad_threshold,
            min_silence_duration_ms=vad_min_silence_duration_ms,
        )
        
        # Session state
        audio_buffer = np.array([], dtype=np.float32)
        chunk_size = int(chunk_duration * config.SAMPLERATE)
        speech_count = 0
        current_audio_begin_time = 0.0
        session_start_time = time.time()
        total_audio_duration = 0.0
        asr_detected = False
        
        # Store session info
        active_sessions[session_id] = {
            "start_time": session_start_time,
            "speech_count": speech_count,
            "total_duration": 0.0
        }
        
        # Main processing loop
        while True:
            try:
                # Receive audio data
                data = await websocket.receive_bytes()
                
                # Decode MP3 audio data
                buffer = io.BytesIO(data)
                buffer.name = "audio.mp3"
                
                try:
                    samples, sr = sf.read(buffer, dtype="float32")
                    if len(samples) > 0:
                        audio_buffer = np.concatenate((audio_buffer, samples))
                        total_audio_duration += len(samples) / sr
                        
                        # Check for maximum duration limit
                        if total_audio_duration > config.MAX_AUDIO_DURATION:
                            status_msg = StatusMessage(
                                level="warning",
                                message=f"Maximum audio duration ({config.MAX_AUDIO_DURATION}s) reached",
                                timestamp=time.time(),
                                session_id=session_id
                            )
                            await websocket.send_text(status_msg.model_dump_json())
                            
                except sf.LibsndfileError as e:
                    logger.warning(f"Audio decode error in session {session_id}: {e}")
                    continue
                finally:
                    buffer.close()
                
                # Validate sample rate
                if sr != config.SAMPLERATE:
                    error_msg = StatusMessage(
                        level="error",
                        message=f"Sample rate mismatch: expected {config.SAMPLERATE}, got {sr}",
                        timestamp=time.time(),
                        session_id=session_id
                    )
                    await websocket.send_text(error_msg.model_dump_json())
                    continue
                
                # Process audio chunks
                while len(audio_buffer) >= chunk_size:
                    chunk = audio_buffer[:chunk_size]
                    audio_buffer = audio_buffer[chunk_size:]
                    
                    # VAD processing
                    for speech_dict, speech_samples in vad_iterator(chunk):
                        current_timestamp = time.time()
                        
                        # Handle speech start
                        if "start" in speech_dict:
                            sensevoice_model.reset()
                            current_audio_begin_time = speech_dict["start"] / config.SAMPLERATE
                            
                            if asr_detected:
                                logger.debug(f"Session {session_id} - Speech {speech_count}: VAD interrupted")
                                speech_count += 1
                            
                            asr_detected = False
                            logger.debug(f"Session {session_id} - Speech {speech_count}: VAD start at {current_audio_begin_time:.2f}s")
                            
                            # Send VAD start event
                            vad_event = VADEvent(
                                is_active=True,
                                timestamp=current_timestamp,
                                session_id=session_id
                            )
                            await websocket.send_text(vad_event.model_dump_json())
                        
                        is_last = "end" in speech_dict
                        
                        # Process speech samples with SenseVoice
                        for res in sensevoice_model.streaming_inference(speech_samples, is_last):
                            if len(res["text"]) > 0:
                                asr_detected = True
                                
                                # Create transcription segments with timestamps
                                segments = []
                                if "timestamps" in res and res["timestamps"]:
                                    for i, ts in enumerate(res["timestamps"]):
                                        if i < len(res["text"]):
                                            segments.append(TranscriptionSegment(
                                                start_time=current_audio_begin_time + (ts / 1000.0),
                                                text=res["text"][i:i+1] if i < len(res["text"]) else "",
                                                is_partial=not is_last
                                            ))
                                
                                # Create transcription response
                                transcription_chunk = TranscriptionChunk(
                                    timestamps=res.get("timestamps", []),
                                    raw_text=res["text"],
                                    segments=segments
                                )
                                
                                transcription_response = TranscriptionResponse(
                                    session_id=session_id,
                                    chunk_id=speech_count,
                                    timestamp=current_timestamp,
                                    begin_at=current_audio_begin_time,
                                    data=transcription_chunk,
                                    is_final=False,
                                    vad_active=True
                                )
                                
                                await websocket.send_text(transcription_response.model_dump_json())
                        
                        # Handle speech end
                        if is_last:
                            if asr_detected:
                                # Send final transcription
                                transcription_response.is_final = True
                                transcription_response.end_at = speech_dict["end"] / config.SAMPLERATE
                                transcription_response.vad_active = False
                                
                                await websocket.send_text(transcription_response.model_dump_json())
                                
                                logger.info(f"Session {session_id} - Speech {speech_count} completed: '{transcription_response.data.raw_text}' ({current_audio_begin_time:.2f}s - {transcription_response.end_at:.2f}s)")
                                speech_count += 1
                            else:
                                logger.debug(f"Session {session_id} - Speech {speech_count}: VAD end, no speech detected")
                            
                            asr_detected = False
                            
                            # Send VAD end event
                            vad_event = VADEvent(
                                is_active=False,
                                timestamp=time.time(),
                                session_id=session_id
                            )
                            await websocket.send_text(vad_event.model_dump_json())
                
                # Update session info
                active_sessions[session_id].update({
                    "speech_count": speech_count,
                    "total_duration": total_audio_duration
                })
                
            except Exception as e:
                logger.error(f"Error processing audio in session {session_id}: {e}")
                error_msg = StatusMessage(
                    level="error",
                    message=f"Audio processing error: {str(e)}",
                    timestamp=time.time(),
                    session_id=session_id
                )
                await websocket.send_text(error_msg.model_dump_json())
                
    except WebSocketDisconnect:
        logger.info(f"Session {session_id} disconnected by client")
    except Exception as e:
        logger.error(f"Session {session_id} error: {e}")
    finally:
        # Cleanup session
        if session_id in active_sessions:
            session_duration = time.time() - active_sessions[session_id]["start_time"]
            logger.info(f"Session {session_id} cleanup - Duration: {session_duration:.2f}s, Speech segments: {active_sessions[session_id]['speech_count']}")
            del active_sessions[session_id]
        
        # Cleanup models
        try:
            if 'sensevoice_model' in locals():
                sensevoice_model.reset()
                del sensevoice_model
            if 'vad_iterator' in locals():
                del vad_iterator
            if 'audio_buffer' in locals():
                del audio_buffer
        except Exception as e:
            logger.warning(f"Cleanup error for session {session_id}: {e}")


if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting Enhanced ASR Server on {config.HOST}:{config.PORT}")
    logger.info(f"Model: {config.SENSEVOICE_MODEL_PATH}, Device: {config.DEVICE}")
    
    uvicorn.run(
        app, 
        host=config.HOST, 
        port=config.PORT,
        log_level="info" if not config.DEBUG else "debug"
    )