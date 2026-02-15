#!/bin/bash

# Vani-Setu Setup Script

echo "Setting up Vani-Setu project..."

# Backend setup
echo "Setting up Python backend..."
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cd ..

# Frontend setup
echo "Setting up React frontend..."
cd frontend
npm install
cd ..

# Create .env file from example
if [ ! -f .env ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
    echo "Please update .env with your AWS account details"
fi

echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Update .env file with your AWS account ID and region"
echo "2. Deploy infrastructure: cd infrastructure && sam build && sam deploy --guided"
echo "3. Start frontend dev server: cd frontend && npm run dev"
