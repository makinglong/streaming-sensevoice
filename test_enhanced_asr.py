#!/usr/bin/env python3
"""
Enhanced ASR System Test Script
测试增强版ASR系统的基本功能

Usage:
    python test_enhanced_asr.py
"""

import sys
import os
import json
import time
import asyncio
import websockets
import subprocess
from pathlib import Path


def print_test_header(test_name):
    """Print test section header"""
    print(f"\n{'='*60}")
    print(f"🧪 {test_name}")
    print('='*60)


def test_file_structure():
    """Test if all required files exist"""
    print_test_header("文件结构测试")
    
    required_files = [
        "enhanced_asr_server.py",
        "enhanced_asr_client.html", 
        "requirements-enhanced.txt",
        "deploy_enhanced_asr.py",
        "README_enhanced.md"
    ]
    
    missing_files = []
    for file_path in required_files:
        if os.path.exists(file_path):
            size = os.path.getsize(file_path)
            print(f"✅ {file_path} ({size} bytes)")
        else:
            missing_files.append(file_path)
            print(f"❌ {file_path} - 文件不存在")
    
    if missing_files:
        print(f"\n❌ 缺少文件: {', '.join(missing_files)}")
        return False
    else:
        print("\n✅ 所有必需文件存在")
        return True


def test_python_imports():
    """Test if required Python modules can be imported"""
    print_test_header("Python 模块导入测试")
    
    # Core modules that should always be available
    core_modules = [
        "json", "time", "asyncio", "subprocess", "pathlib",
        "urllib.parse", "io", "uuid", "platform"
    ]
    
    # Optional modules (may not be installed yet)
    optional_modules = [
        "fastapi", "uvicorn", "websockets", "pydantic", 
        "numpy", "soundfile", "loguru"
    ]
    
    success_count = 0
    total_count = len(core_modules) + len(optional_modules)
    
    print("核心模块:")
    for module in core_modules:
        try:
            __import__(module)
            print(f"✅ {module}")
            success_count += 1
        except ImportError as e:
            print(f"❌ {module} - {e}")
    
    print("\n可选模块 (可能需要安装):")
    for module in optional_modules:
        try:
            __import__(module)
            print(f"✅ {module}")
            success_count += 1
        except ImportError as e:
            print(f"⚠️  {module} - {e}")
    
    print(f"\n📊 导入成功: {success_count}/{total_count}")
    return success_count >= len(core_modules)


def test_server_syntax():
    """Test server script syntax"""
    print_test_header("服务器脚本语法测试")
    
    try:
        result = subprocess.run([
            sys.executable, "-m", "py_compile", "enhanced_asr_server.py"
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ 服务器脚本语法正确")
            return True
        else:
            print(f"❌ 语法错误: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ 语法检查超时")
        return False
    except Exception as e:
        print(f"❌ 语法检查失败: {e}")
        return False


def test_deployment_script():
    """Test deployment script functionality"""
    print_test_header("部署脚本测试")
    
    try:
        result = subprocess.run([
            sys.executable, "deploy_enhanced_asr.py", "--check-system"
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ 部署脚本运行正常")
            print("📊 系统检查输出:")
            print(result.stdout)
            return True
        else:
            print(f"❌ 部署脚本错误: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ 部署脚本运行超时")
        return False
    except Exception as e:
        print(f"❌ 部署脚本测试失败: {e}")
        return False


def test_html_structure():
    """Test HTML client structure"""
    print_test_header("HTML 客户端结构测试")
    
    try:
        with open("enhanced_asr_client.html", "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check for essential HTML elements
        checks = [
            ("<!DOCTYPE html>", "HTML5 文档类型"),
            ("<title>", "页面标题"),
            ("WebSocket", "WebSocket 功能"),
            ("recordButton", "录音按钮"),
            ("transcriptionContent", "识别结果区域"),
            ("statusIndicator", "状态指示器"),
            ("Recorder(", "录音器初始化"),
        ]
        
        passed = 0
        for check, description in checks:
            if check in content:
                print(f"✅ {description}")
                passed += 1
            else:
                print(f"❌ {description} - 未找到 '{check}'")
        
        print(f"\n📊 结构检查: {passed}/{len(checks)}")
        return passed == len(checks)
        
    except Exception as e:
        print(f"❌ HTML 文件读取失败: {e}")
        return False


async def test_websocket_connection():
    """Test WebSocket connection (if server is running)"""
    print_test_header("WebSocket 连接测试")
    
    try:
        # Try to connect to WebSocket
        uri = "ws://localhost:8000/api/realtime/ws"
        async with websockets.connect(uri, timeout=5) as websocket:
            print("✅ WebSocket 连接成功")
            
            # Wait for session message
            message = await asyncio.wait_for(websocket.recv(), timeout=5)
            data = json.loads(message)
            
            if data.get("type") == "session":
                print(f"✅ 收到会话信息: {data.get('session_id', 'N/A')[:8]}...")
                return True
            else:
                print(f"⚠️  收到意外消息类型: {data.get('type')}")
                return False
                
    except websockets.exceptions.ConnectionRefused:
        print("⚠️  WebSocket 连接被拒绝 (服务器可能未运行)")
        return None  # Not a failure, just server not running
    except asyncio.TimeoutError:
        print("❌ WebSocket 连接超时")
        return False
    except Exception as e:
        print(f"❌ WebSocket 连接测试失败: {e}")
        return False


def generate_test_report(results):
    """Generate test report"""
    print_test_header("测试报告")
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result is True)
    failed_tests = sum(1 for result in results.values() if result is False)
    skipped_tests = sum(1 for result in results.values() if result is None)
    
    print(f"📊 测试统计:")
    print(f"   总测试数: {total_tests}")
    print(f"   通过: {passed_tests} ✅")
    print(f"   失败: {failed_tests} ❌")
    print(f"   跳过: {skipped_tests} ⚠️")
    
    success_rate = (passed_tests / (total_tests - skipped_tests)) * 100 if total_tests > skipped_tests else 0
    print(f"   成功率: {success_rate:.1f}%")
    
    print(f"\n📋 详细结果:")
    for test_name, result in results.items():
        if result is True:
            status = "✅ 通过"
        elif result is False:
            status = "❌ 失败"
        else:
            status = "⚠️  跳过"
        print(f"   {test_name}: {status}")
    
    # Provide recommendations
    print(f"\n💡 建议:")
    if failed_tests == 0:
        print("   🎉 所有测试通过！系统准备就绪。")
    else:
        if not results.get("文件结构"):
            print("   📁 请确保所有必需文件都存在")
        if not results.get("Python模块"):
            print("   📦 请运行: python deploy_enhanced_asr.py --install-deps")
        if not results.get("服务器语法"):
            print("   🐛 请检查服务器脚本的语法错误")
        if not results.get("HTML结构"):
            print("   🌐 请检查HTML客户端文件的完整性")
    
    if results.get("WebSocket连接") is None:
        print("   🚀 要测试WebSocket连接，请先启动服务器:")
        print("      python deploy_enhanced_asr.py --start-server")


async def main():
    """Main test function"""
    print("🔬 Enhanced ASR System Test Suite")
    print("增强版ASR系统测试套件")
    print("="*60)
    
    # Run all tests
    results = {}
    
    results["文件结构"] = test_file_structure()
    results["Python模块"] = test_python_imports()
    results["服务器语法"] = test_server_syntax()
    results["部署脚本"] = test_deployment_script()
    results["HTML结构"] = test_html_structure()
    results["WebSocket连接"] = await test_websocket_connection()
    
    # Generate report
    generate_test_report(results)
    
    # Return overall success
    failed_count = sum(1 for result in results.values() if result is False)
    return failed_count == 0


if __name__ == "__main__":
    try:
        success = asyncio.run(main())
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⏹️  测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n💥 测试运行失败: {e}")
        sys.exit(1)