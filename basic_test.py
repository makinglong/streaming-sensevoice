#!/usr/bin/env python3
"""
Basic ASR System Test Script
基础ASR系统测试脚本 - 不依赖外部模块

Usage:
    python basic_test.py
"""

import sys
import os
import json
import subprocess


def print_test_header(test_name):
    """Print test section header"""
    print(f"\n{'='*50}")
    print(f"🧪 {test_name}")
    print('='*50)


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
            print(f"✅ {file_path} ({size:,} bytes)")
        else:
            missing_files.append(file_path)
            print(f"❌ {file_path} - 文件不存在")
    
    if missing_files:
        print(f"\n❌ 缺少文件: {', '.join(missing_files)}")
        return False
    else:
        print("\n✅ 所有必需文件存在")
        return True


def test_python_syntax():
    """Test Python scripts syntax"""
    print_test_header("Python 脚本语法测试")
    
    python_files = [
        "enhanced_asr_server.py",
        "deploy_enhanced_asr.py"
    ]
    
    all_passed = True
    for file_path in python_files:
        if not os.path.exists(file_path):
            print(f"⚠️  {file_path} - 文件不存在")
            continue
            
        try:
            result = subprocess.run([
                sys.executable, "-m", "py_compile", file_path
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                print(f"✅ {file_path} - 语法正确")
            else:
                print(f"❌ {file_path} - 语法错误:")
                print(f"   {result.stderr}")
                all_passed = False
                
        except Exception as e:
            print(f"❌ {file_path} - 检查失败: {e}")
            all_passed = False
    
    return all_passed


def test_html_structure():
    """Test HTML client structure"""
    print_test_header("HTML 客户端结构测试")
    
    html_file = "enhanced_asr_client.html"
    if not os.path.exists(html_file):
        print(f"❌ {html_file} 不存在")
        return False
    
    try:
        with open(html_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check for essential HTML elements
        checks = [
            ("<!DOCTYPE html>", "HTML5 文档类型"),
            ("<title>", "页面标题"),
            ("WebSocket", "WebSocket 功能"),
            ("recordButton", "录音按钮"),
            ("transcriptionContent", "识别结果区域"),
            ("statusIndicator", "状态指示器"),
            ("toggleRecording", "录音切换函数"),
            ("Recorder(", "录音器初始化"),
        ]
        
        passed = 0
        for check, description in checks:
            if check in content:
                print(f"✅ {description}")
                passed += 1
            else:
                print(f"❌ {description}")
        
        print(f"\n📊 HTML结构检查: {passed}/{len(checks)}")
        return passed >= len(checks) * 0.8  # 80% pass rate
        
    except Exception as e:
        print(f"❌ HTML 文件读取失败: {e}")
        return False


def test_requirements_file():
    """Test requirements file"""
    print_test_header("依赖文件测试")
    
    req_file = "requirements-enhanced.txt"
    if not os.path.exists(req_file):
        print(f"❌ {req_file} 不存在")
        return False
    
    try:
        with open(req_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check for essential packages
        essential_packages = [
            "fastapi", "uvicorn", "funasr", "torch", 
            "soundfile", "pysilero", "pydantic", "loguru"
        ]
        
        found_packages = 0
        for package in essential_packages:
            if package in content.lower():
                print(f"✅ {package}")
                found_packages += 1
            else:
                print(f"❌ {package} - 未找到")
        
        print(f"\n📊 依赖包检查: {found_packages}/{len(essential_packages)}")
        return found_packages >= len(essential_packages) * 0.8
        
    except Exception as e:
        print(f"❌ 依赖文件读取失败: {e}")
        return False


def test_deployment_script():
    """Test deployment script basic functionality"""
    print_test_header("部署脚本测试")
    
    deploy_script = "deploy_enhanced_asr.py"
    if not os.path.exists(deploy_script):
        print(f"❌ {deploy_script} 不存在")
        return False
    
    try:
        # Test help output
        result = subprocess.run([
            sys.executable, deploy_script, "--help"
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0:
            print("✅ 帮助信息正常显示")
            
            # Check for essential options
            help_text = result.stdout
            options = ["--check-system", "--install-deps", "--start-server"]
            found_options = 0
            
            for option in options:
                if option in help_text:
                    print(f"✅ {option} 选项存在")
                    found_options += 1
                else:
                    print(f"❌ {option} 选项缺失")
            
            print(f"\n📊 选项检查: {found_options}/{len(options)}")
            return found_options == len(options)
        else:
            print(f"❌ 脚本执行失败: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 部署脚本测试失败: {e}")
        return False


def test_readme():
    """Test README file"""
    print_test_header("文档测试")
    
    readme_file = "README_enhanced.md"
    if not os.path.exists(readme_file):
        print(f"❌ {readme_file} 不存在")
        return False
    
    try:
        with open(readme_file, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check for essential sections
        sections = [
            "# Enhanced ASR", "## ✨ 特性", "## 🚀 快速开始", 
            "## 🎯 使用方法", "## 📊 API 接口", "## 🔧 配置选项"
        ]
        
        found_sections = 0
        for section in sections:
            if section in content:
                print(f"✅ {section}")
                found_sections += 1
            else:
                print(f"❌ {section}")
        
        file_size = len(content)
        print(f"\n📊 文档检查: {found_sections}/{len(sections)}")
        print(f"📄 文档大小: {file_size:,} 字符")
        
        return found_sections >= len(sections) * 0.8 and file_size > 5000
        
    except Exception as e:
        print(f"❌ 文档读取失败: {e}")
        return False


def generate_test_report(results):
    """Generate test report"""
    print_test_header("测试报告")
    
    total_tests = len(results)
    passed_tests = sum(1 for result in results.values() if result is True)
    failed_tests = sum(1 for result in results.values() if result is False)
    
    print(f"📊 测试统计:")
    print(f"   总测试数: {total_tests}")
    print(f"   通过: {passed_tests} ✅")
    print(f"   失败: {failed_tests} ❌")
    
    success_rate = (passed_tests / total_tests) * 100 if total_tests > 0 else 0
    print(f"   成功率: {success_rate:.1f}%")
    
    print(f"\n📋 详细结果:")
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"   {test_name}: {status}")
    
    # Provide recommendations
    print(f"\n💡 建议:")
    if failed_tests == 0:
        print("   🎉 所有基础测试通过！")
        print("   🚀 可以尝试启动服务:")
        print("      python3 deploy_enhanced_asr.py --start-server")
    else:
        print("   🔧 需要修复失败的测试项目")
        if not results.get("文件结构"):
            print("   📁 请确保所有必需文件都存在")
        if not results.get("Python语法"):
            print("   🐛 请修复Python脚本的语法错误")
        if not results.get("HTML结构"):
            print("   🌐 请检查HTML客户端文件的完整性")
        if not results.get("依赖文件"):
            print("   📦 请检查requirements文件的完整性")
    
    return success_rate >= 80


def main():
    """Main test function"""
    print("🔬 Enhanced ASR System Basic Test Suite")
    print("增强版ASR系统基础测试套件")
    print("="*50)
    
    # Run all tests
    results = {}
    
    results["文件结构"] = test_file_structure()
    results["Python语法"] = test_python_syntax()
    results["HTML结构"] = test_html_structure()
    results["依赖文件"] = test_requirements_file()
    results["部署脚本"] = test_deployment_script()
    results["文档"] = test_readme()
    
    # Generate report
    success = generate_test_report(results)
    
    return success


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⏹️  测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n💥 测试运行失败: {e}")
        sys.exit(1)