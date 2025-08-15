#!/usr/bin/env python3
"""
Setup script for RAG Pipeline Performance Testing System
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"Running: {description}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✓ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 8):
        print("✗ Python 3.8+ is required")
        return False
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def install_dependencies():
    """Install Python dependencies"""
    if not run_command("pip install -r requirements.txt", "Installing Python dependencies"):
        return False
    return True

def install_genai_perf():
    """Install GenAI-Perf"""
    if not run_command("pip install genai-perf", "Installing GenAI-Perf"):
        return False
    return True

def create_directories():
    """Create necessary directories"""
    directories = [
        "extracted_pdfs",
        "generated_questions", 
        "genai_perf_results",
        "common_crawl_data"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✓ Created directory: {directory}")
    
    return True

def setup_environment():
    """Set up environment file"""
    env_file = Path(".env")
    env_example = Path("env.example")
    
    if env_file.exists():
        print("✓ .env file already exists")
        return True
    
    if env_example.exists():
        shutil.copy(env_example, env_file)
        print("✓ Created .env file from template")
        print("⚠️  Please edit .env file with your configuration")
        return True
    else:
        print("✗ env.example not found")
        return False

def check_genai_perf_installation():
    """Verify GenAI-Perf installation"""
    try:
        result = subprocess.run(["genai-perf", "--version"], 
                              capture_output=True, text=True, check=True)
        print(f"✓ GenAI-Perf installed: {result.stdout.strip()}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ GenAI-Perf not found or not working")
        return False

def validate_setup():
    """Validate the setup"""
    print("\nValidating setup...")
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Check GenAI-Perf
    if not check_genai_perf_installation():
        return False
    
    # Check environment file
    if not Path(".env").exists():
        print("✗ .env file not found")
        return False
    
    # Check directories
    required_dirs = ["extracted_pdfs", "generated_questions", "genai_perf_results"]
    for directory in required_dirs:
        if not Path(directory).exists():
            print(f"✗ Directory not found: {directory}")
            return False
    
    print("✓ Setup validation passed")
    return True

def main():
    """Main setup function"""
    print("=" * 60)
    print("RAG Pipeline Performance Testing Setup")
    print("=" * 60)
    
    # Step 1: Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Step 2: Create directories
    print("\nCreating directories...")
    if not create_directories():
        sys.exit(1)
    
    # Step 3: Install dependencies
    print("\nInstalling dependencies...")
    if not install_dependencies():
        sys.exit(1)
    
    # Step 4: Install GenAI-Perf
    print("\nInstalling GenAI-Perf...")
    if not install_genai_perf():
        sys.exit(1)
    
    # Step 5: Setup environment
    print("\nSetting up environment...")
    if not setup_environment():
        sys.exit(1)
    
    # Step 6: Validate setup
    print("\nValidating setup...")
    if not validate_setup():
        print("\nSetup validation failed. Please check the errors above.")
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Setup completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Edit .env file with your OpenAI API key and configuration")
    print("2. Place Common Crawl PDF files in ./extracted_pdfs/")
    print("3. Ensure your RAG pipeline is running")
    print("4. Run: python main.py")
    print("\nFor more information, see README.md")

if __name__ == "__main__":
    main()
