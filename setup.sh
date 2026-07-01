#!/bin/bash
echo "========================================"
echo "🚀 IMAGE CLEANER - Setup Script"
echo "========================================"

# Check Python
python3 --version || { echo "❌ Python3 not found"; exit 1; }

# Check if .env exists
if [ ! -f ".env" ]; then
    echo ""
    echo "⚠️ .env file not found!"
    echo "Copy .env.example to .env and fill in your values:"
    echo "  cp .env.example .env"
    echo ""
    echo "Then run this script again."
    exit 1
fi

# Check if service-account-key.json exists
if [ ! -f "service-account-key.json" ]; then
    echo ""
    echo "⚠️ service-account-key.json not found!"
    echo "Download your Firebase service account key from:"
    echo "  Firebase Console > Project Settings > Service Accounts"
    echo "  Then save it as 'service-account-key.json' in this folder"
    echo ""
    echo "Press Enter to continue anyway, or Ctrl+C to cancel"
    read
fi

# Create virtual environment
echo ""
echo "📌 Creating virtual environment..."
python3 -m venv venv

# Activate and install
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "✅ Setup Complete!"
echo ""
echo "To activate the environment:"
echo "  source venv/bin/activate"
echo ""
echo "To test a single image:"
echo "  python test_one.py"
echo ""
echo "To test 5 escorts:"
echo "  python test_five.py"
echo ""
echo "To process all escorts:"
echo "  python main.py"