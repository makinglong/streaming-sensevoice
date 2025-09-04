#!/usr/bin/env python3
"""
Enhanced ASR Deployment Script
自动部署和启动增强版ASR流式识别服务

Usage:
    python deploy_enhanced_asr.py [options]
    
Options:
    --install-deps    Install required dependencies
    --check-system    Check system requirements
    --start-server    Start the ASR server
    --host HOST       Server host (default: 127.0.0.1)
    --port PORT       Server port (default: 8000)
    --device DEVICE   Device to use (cpu/cuda, default: cpu)
    --model MODEL     SenseVoice model path (default: iic/SenseVoiceSmall)
"""

import argparse
import subprocess
import sys
import os
import platform
import importlib.util
from pathlib import Path
import json
import time


def print_banner():
    """Print application banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════╗
    ║                Enhanced ASR Service                      ║
    ║           基于 SenseVoice 的实时语音识别服务               ║
    ║                                                          ║
    ║  Features:                                               ║
    ║  • Real-time streaming ASR with timestamps              ║
    ║  • WebSocket interface for web clients                  ║
    ║  • Modern responsive web UI                             ║
    ║  • Voice Activity Detection (VAD)                       ║
    ║  • Session management and error handling                ║
    ╚══════════════════════════════════════════════════════════╝
    """
    print(banner)


def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Error: Python 3.8 or higher is required")
        print(f"   Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True


def check_system_requirements():
    """Check system requirements"""
    print("\n🔍 Checking system requirements...")
    
    if not check_python_version():
        return False
    
    # Check operating system
    os_name = platform.system()
    print(f"✅ Operating System: {os_name} {platform.release()}")
    
    # Check available memory
    try:
        if os_name == "Linux":
            with open('/proc/meminfo', 'r') as f:
                meminfo = f.read()
                for line in meminfo.split('\n'):
                    if 'MemTotal:' in line:
                        mem_total = int(line.split()[1]) // 1024  # Convert to MB
                        print(f"✅ Total Memory: {mem_total} MB")
                        if mem_total < 2048:
                            print("⚠️  Warning: Less than 2GB RAM available. Performance may be affected.")
                        break
    except Exception as e:
        print(f"⚠️  Could not check memory: {e}")
    
    # Check disk space
    try:
        statvfs = os.statvfs('.')
        free_space = (statvfs.f_frsize * statvfs.f_bavail) // (1024**3)  # GB
        print(f"✅ Free disk space: {free_space} GB")
        if free_space < 5:
            print("⚠️  Warning: Less than 5GB free space. Model downloads may fail.")
    except Exception as e:
        print(f"⚠️  Could not check disk space: {e}")
    
    return True


def check_package_installed(package_name):
    """Check if a Python package is installed"""
    spec = importlib.util.find_spec(package_name)
    return spec is not None


def install_dependencies():
    """Install required dependencies"""
    print("\n📦 Installing dependencies...")
    
    requirements_file = "requirements-enhanced.txt"
    if not os.path.exists(requirements_file):
        print(f"❌ Error: {requirements_file} not found")
        return False
    
    try:
        # Upgrade pip first
        print("📦 Upgrading pip...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                      check=True, capture_output=True, text=True)
        
        # Install requirements
        print(f"📦 Installing packages from {requirements_file}...")
        result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", requirements_file], 
                              check=True, capture_output=True, text=True)
        
        print("✅ Dependencies installed successfully")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        print(f"   stdout: {e.stdout}")
        print(f"   stderr: {e.stderr}")
        return False


def check_model_availability(model_path):
    """Check if the SenseVoice model is available"""
    print(f"\n🤖 Checking model availability: {model_path}")
    
    try:
        # Try to import and check model
        from funasr import AutoModel
        
        print("📥 Loading model (this may take a while on first run)...")
        model = AutoModel(model=model_path, device="cpu", disable_log=True)
        print("✅ Model loaded successfully")
        del model  # Free memory
        return True
        
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        print("💡 The model will be downloaded automatically on first use")
        return False


def create_startup_script():
    """Create a startup script for the service"""
    script_content = """#!/bin/bash
# Enhanced ASR Service Startup Script

echo "Starting Enhanced ASR Service..."

# Set environment variables
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Start the server
python enhanced_asr_server.py \\
    --host 0.0.0.0 \\
    --port 8000 \\
    --device cpu \\
    --sensevoice-model-path iic/SenseVoiceSmall

echo "Enhanced ASR Service stopped"
"""
    
    with open("start_asr_service.sh", "w") as f:
        f.write(script_content)
    
    # Make executable
    os.chmod("start_asr_service.sh", 0o755)
    print("✅ Created startup script: start_asr_service.sh")


def start_server(host, port, device, model_path):
    """Start the ASR server"""
    print(f"\n🚀 Starting Enhanced ASR Server...")
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    print(f"   Device: {device}")
    print(f"   Model: {model_path}")
    print(f"   Web Interface: http://{host}:{port}")
    print("\n" + "="*60)
    
    try:
        # Set environment variables
        env = os.environ.copy()
        env.update({
            "SENSEVOICE_MODEL_PATH": model_path,
            "DEVICE": device,
            "HOST": host,
            "PORT": str(port)
        })
        
        # Start the server
        subprocess.run([
            sys.executable, "enhanced_asr_server.py",
            "--host", host,
            "--port", str(port),
            "--device", device,
            "--sensevoice-model-path", model_path
        ], env=env)
        
    except KeyboardInterrupt:
        print("\n\n🛑 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting server: {e}")


def main():
    """Main deployment function"""
    parser = argparse.ArgumentParser(
        description="Enhanced ASR Service Deployment Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python deploy_enhanced_asr.py --check-system
  python deploy_enhanced_asr.py --install-deps
  python deploy_enhanced_asr.py --start-server
  python deploy_enhanced_asr.py --start-server --host 0.0.0.0 --port 8080 --device cuda
        """
    )
    
    parser.add_argument("--install-deps", action="store_true",
                       help="Install required dependencies")
    parser.add_argument("--check-system", action="store_true",
                       help="Check system requirements")
    parser.add_argument("--start-server", action="store_true",
                       help="Start the ASR server")
    parser.add_argument("--host", default="127.0.0.1",
                       help="Server host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000,
                       help="Server port (default: 8000)")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"],
                       help="Device to use (default: cpu)")
    parser.add_argument("--model", default="iic/SenseVoiceSmall",
                       help="SenseVoice model path (default: iic/SenseVoiceSmall)")
    
    args = parser.parse_args()
    
    print_banner()
    
    # If no specific action is requested, show help
    if not any([args.install_deps, args.check_system, args.start_server]):
        print("🤔 No action specified. Here are the available options:\n")
        parser.print_help()
        return
    
    # Check system requirements
    if args.check_system or args.install_deps or args.start_server:
        if not check_system_requirements():
            print("\n❌ System requirements check failed")
            return
    
    # Install dependencies
    if args.install_deps:
        if not install_dependencies():
            print("\n❌ Dependency installation failed")
            return
    
    # Check model availability before starting server
    if args.start_server:
        # Verify required files exist
        required_files = ["enhanced_asr_server.py", "enhanced_asr_client.html"]
        missing_files = [f for f in required_files if not os.path.exists(f)]
        
        if missing_files:
            print(f"❌ Error: Required files missing: {', '.join(missing_files)}")
            return
        
        # Check if dependencies are installed
        required_packages = ["fastapi", "uvicorn", "funasr", "torch", "soundfile", "pysilero"]
        missing_packages = [pkg for pkg in required_packages if not check_package_installed(pkg)]
        
        if missing_packages:
            print(f"❌ Error: Required packages not installed: {', '.join(missing_packages)}")
            print("   Run with --install-deps to install them")
            return
        
        # Create startup script
        create_startup_script()
        
        # Check model (optional, will download if needed)
        check_model_availability(args.model)
        
        # Start the server
        start_server(args.host, args.port, args.device, args.model)


if __name__ == "__main__":
    main()