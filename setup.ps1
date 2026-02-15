# Vani-Setu Setup Script for Windows

Write-Host "Setting up Vani-Setu project..."

# Backend setup
Write-Host "Setting up Python backend..."
Set-Location backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Set-Location ..

# Frontend setup
Write-Host "Setting up React frontend..."
Set-Location frontend
npm install
Set-Location ..

# Create .env file from example
if (-not (Test-Path .env)) {
    Write-Host "Creating .env file from .env.example..."
    Copy-Item .env.example .env
    Write-Host "Please update .env with your AWS account details"
}

Write-Host "Setup complete!"
Write-Host ""
Write-Host "Next steps:"
Write-Host "1. Update .env file with your AWS account ID and region"
Write-Host "2. Deploy infrastructure: cd infrastructure; sam build; sam deploy --guided"
Write-Host "3. Start frontend dev server: cd frontend; npm run dev"
