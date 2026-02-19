#!/bin/bash

# Automated Schrodinger Workflow Manager
# Wrapper script for complete local-to-remote automation
#
# Usage:
#   ./auto_workflow.sh [prep_script] [monitor_hours]
#
# Examples:
#   ./auto_workflow.sh prep_jobs.sh 12
#   ./auto_workflow.sh glide_docking_prep_jobs.sh 24

set -e  # Exit on any error

# =============================================================================
# CONFIGURATION
# =============================================================================

CONFIG_FILE="config_remote.json"
PREP_SCRIPT="${1:-prep_jobs.sh}"
MONITOR_HOURS="${2:-24}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# =============================================================================
# FUNCTIONS
# =============================================================================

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

check_prerequisites() {
    log_info "Checking prerequisites..."
    
    # Check if Python 3 is available
    if ! command -v python3 >/dev/null 2>&1; then
        log_error "Python 3 is required but not installed"
        exit 1
    fi
    
    # Check if pip is available
    if ! command -v pip3 >/dev/null 2>&1 && ! python3 -m pip --version >/dev/null 2>&1; then
        log_error "pip is required but not installed"
        exit 1
    fi
    
    # Check if configuration file exists
    if [ ! -f "$CONFIG_FILE" ]; then
        log_error "Configuration file not found: $CONFIG_FILE"
        log_info "Please create it by copying and editing the example:"
        log_info "  cp config_remote.json.example $CONFIG_FILE"
        exit 1
    fi
    
    # Check if required scripts exist
    if [ ! -f "$PREP_SCRIPT" ]; then
        log_error "Preparation script not found: $PREP_SCRIPT"
        exit 1
    fi
    
    log_success "Prerequisites check passed"
}

install_dependencies() {
    log_info "Installing Python dependencies..."
    
    if [ -f "requirements.txt" ]; then
        pip3 install -r requirements.txt --user
        log_success "Dependencies installed"
    else
        log_warning "requirements.txt not found, installing manually..."
        pip3 install paramiko scp --user
    fi
}

display_workflow_info() {
    echo ""
    echo "🎯 Automated Schrodinger Workflow"
    echo "================================="
    echo "Configuration: $CONFIG_FILE"
    echo "Preparation Script: $PREP_SCRIPT"
    echo "Monitoring Duration: $MONITOR_HOURS hours"
    echo ""
    echo "This workflow will:"
    echo "  1. 🔄 Sync local files to remote server"
    echo "  2. 🔧 Prepare remote environment"
    echo "  3. 📋 Run job preparation script"
    echo "  4. 🚀 Submit jobs for execution" 
    echo "  5. 👀 Monitor job progress"
    echo "  6. 📥 Download results when complete"
    echo ""
}

run_workflow() {
    log_info "Starting automated workflow..."
    
    python3 remote_sync_manager.py \
        --config "$CONFIG_FILE" \
        --action full_workflow \
        --prep-script "$PREP_SCRIPT" \
        --monitor-hours "$MONITOR_HOURS"
    
    if [ $? -eq 0 ]; then
        log_success "Workflow completed successfully!"
        echo ""
        echo "Results are available in: results/"
        echo "Logs are available in: logs/"
    else
        log_error "Workflow failed!"
        exit 1
    fi
}

# =============================================================================
# MAIN EXECUTION
# =============================================================================

main() {
    clear
    display_workflow_info
    
    # Ask for confirmation
    read -p "Do you want to start the automated workflow? (y/N): " -n 1 -r
    echo
    
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "Workflow cancelled by user"
        exit 0
    fi
    
    check_prerequisites
    install_dependencies
    run_workflow
    
    echo ""
    log_success "🎉 Automated workflow completed!"
    echo ""
    echo "Next steps:"
    echo "  - Review results in results/ directory"
    echo "  - Check logs/ for detailed execution logs"
    echo "  - Commit results to git if satisfied"
}

# =============================================================================
# SCRIPT EXECUTION
# =============================================================================

# Show help if requested
if [[ "$1" == "--help" ]] || [[ "$1" == "-h" ]]; then
    echo "Automated Schrodinger Workflow Manager"
    echo ""
    echo "Usage: $0 [prep_script] [monitor_hours]"
    echo ""
    echo "Arguments:"
    echo "  prep_script    Job preparation script to run (default: prep_jobs.sh)"
    echo "  monitor_hours  Hours to monitor jobs (default: 24)"
    echo ""
    echo "Examples:"
    echo "  $0                                    # Use defaults"
    echo "  $0 prep_jobs.sh 12                   # Custom script, 12 hours monitoring"
    echo "  $0 glide_docking_prep_jobs.sh 48     # Docking workflow, 48 hours"
    echo ""
    echo "Configuration:"
    echo "  Edit config_remote.json with your server details"
    echo ""
    exit 0
fi

# Run main function
main "$@" 