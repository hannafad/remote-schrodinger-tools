#!/bin/bash

# Setup Script for Schrodinger Remote Automation
# Prepares the local environment for automated remote job management

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

echo "🔧 Schrodinger Remote Automation Setup"
echo "======================================"
echo ""

# 1. Check Python 3
log_info "Checking Python 3 installation..."
if command -v python3 >/dev/null 2>&1; then
    PYTHON_VERSION=$(python3 --version)
    log_success "Found: $PYTHON_VERSION"
else
    log_error "Python 3 is required but not found"
    echo "Please install Python 3:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip"
    echo "  RHEL/CentOS:   sudo yum install python3 python3-pip"
    exit 1
fi

# 2. Install Python dependencies
log_info "Installing Python dependencies..."
if [ -f "requirements.txt" ]; then
    pip3 install -r requirements.txt --user
else
    pip3 install paramiko scp --user
fi
log_success "Python dependencies installed"

# 3. Setup configuration
log_info "Setting up configuration..."
if [ ! -f "config_remote.json" ]; then
    if [ -f "config_remote.json.example" ]; then
        cp config_remote.json.example config_remote.json
        log_success "Created config_remote.json from example"
        echo ""
        log_warning "IMPORTANT: Edit config_remote.json with your server details!"
        echo "Required settings:"
        echo "  - remote.hostname: Your server hostname"
        echo "  - remote.username: Your username on the server"
        echo "  - remote.key_file: Path to your SSH key (recommended)"
        echo ""
    else
        log_error "config_remote.json.example not found"
        exit 1
    fi
else
    log_info "config_remote.json already exists"
fi

# 4. Setup SSH key (if not exists)
log_info "Checking SSH key setup..."
if [ ! -f "$HOME/.ssh/id_rsa" ] && [ ! -f "$HOME/.ssh/id_ed25519" ]; then
    echo ""
    log_warning "No SSH key found. For secure authentication, generate one:"
    echo "  ssh-keygen -t rsa -b 4096 -C 'your_email@example.com'"
    echo "  ssh-copy-id username@your-server.edu"
    echo ""
    echo "Or use password authentication (less secure)"
else
    log_success "SSH key found"
fi

# 5. Make scripts executable
log_info "Making scripts executable..."
chmod +x auto_workflow.sh
chmod +x setup_schrodinger.sh
chmod +x prep_jobs.sh
chmod +x glide_grid_prep_jobs.sh
chmod +x glide_docking_prep_jobs.sh
log_success "Scripts are now executable"

# 6. Create necessary directories
log_info "Creating necessary directories..."
mkdir -p logs results
log_success "Directories created"

# 7. Test configuration
echo ""
log_info "Testing configuration..."
if python3 -c "
import json
import sys
try:
    with open('config_remote.json', 'r') as f:
        config = json.load(f)
    
    # Check if remote section exists and has required fields
    if 'remote' not in config:
        print('❌ Missing remote section in config')
        sys.exit(1)
    
    remote = config['remote']
    required_fields = ['hostname', 'username']
    missing = [field for field in required_fields if not remote.get(field)]
    
    if missing:
        print(f'❌ Missing required remote fields: {missing}')
        sys.exit(1)
        
    if not remote.get('key_file') and not remote.get('password'):
        print('⚠ Warning: No authentication method specified')
        
    print('✅ Configuration file is valid')
    
except Exception as e:
    print(f'❌ Configuration file error: {e}')
    sys.exit(1)
"; then
    log_success "Configuration test passed"
else
    log_error "Configuration test failed"
    echo "Please check your config_remote.json file"
    exit 1
fi

echo ""
echo "🎉 Setup completed successfully!"
echo ""
echo "Next steps:"
echo "  1. Edit config_remote.json with your server details"
echo "  2. Test connection: python3 remote_sync_manager.py --config config_remote.json --action sync_to_remote --local-paths setup_schrodinger.sh"
echo "  3. Run your first automated workflow: ./auto_workflow.sh"
echo ""
echo "Quick start examples:"
echo "  ./auto_workflow.sh prep_jobs.sh 12              # Basic job preparation, 12h monitoring"
echo "  ./auto_workflow.sh glide_docking_prep_jobs.sh   # Docking workflow, 24h monitoring"
echo ""
echo "For help: ./auto_workflow.sh --help" 