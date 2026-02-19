# Schrodinger Remote Automation System

🚀 **Fully automated workflow** for running Schrodinger jobs on remote servers with automatic synchronization and monitoring.

## 🎯 What This Automation Does

This system transforms your manual workflow from:
```
Manual: Edit → SCP upload → SSH → Run scripts → Wait → Check → SCP download → Repeat
```

To a fully automated workflow:
```
Automated: ./auto_workflow.sh → ☕ Coffee time → Results ready!
```

### **Workflow Automation:**
1. **🔄 Auto-sync** local changes to remote server
2. **🔧 Auto-setup** remote Schrodinger environment
3. **📋 Auto-run** job preparation scripts
4. **🚀 Auto-submit** jobs for execution
5. **👀 Auto-monitor** job progress with real-time updates
6. **📥 Auto-download** results when jobs complete
7. **📊 Auto-organize** results in local directories

## 🆚 Comparison: Manual vs Automated

| Aspect | Manual Process | Automated Process |
|--------|----------------|-------------------|
| **Time Investment** | Hours of manual work | 5 minutes setup |
| **Error Prone** | High (copy/paste errors) | Low (scripted) |
| **Monitoring** | Manual checking every hour | Automatic with notifications |
| **Scalability** | Difficult with many jobs | Easily handles hundreds |
| **Reproducibility** | Variable | Consistent every time |
| **Multitasking** | Must stay focused | Set and forget |

## 📊 Difficulty Rating: 6.5/10 (Medium-Hard)

**Breakdown:**
- **Initial Setup**: 4/10 (Medium-Easy) - One-time configuration
- **Basic Usage**: 3/10 (Easy) - Single command execution  
- **Advanced Features**: 8/10 (Hard) - Custom monitoring and error handling
- **Troubleshooting**: 7/10 (Medium-Hard) - Network and SSH issues

## 🏗️ Architecture Overview

```
Local Machine                    Remote Server
─────────────────                ─────────────────
│                               │
│ 📁 Repository                 │ 🖥️  Home Directory
│ ├── jobs/                     │ ├── jobs/
│ ├── ligands/                  │ ├── ligands/  
│ ├── grids/                    │ ├── grids/
│ └── scripts                   │ └── scripts
│                               │
│ 🔧 Automation                 │ 🔧 Execution
│ ├── auto_workflow.sh          │ ├── setup_schrodinger.sh
│ ├── remote_sync_manager.py    │ ├── job preparation
│ └── config_remote.json        │ ├── job execution
│                               │ └── result generation
│                               │
│ 📊 Results                    │
│ ├── logs/                     │
│ └── results/                  │
     └── downloaded_jobs/        │
```

## 🚀 Quick Start

### 1. Initial Setup (One-time)
```bash
# Run the setup script
./setup_automation.sh

# Edit configuration with your server details
nano config_remote.json
```

### 2. Configure Remote Connection
Edit `config_remote.json`:
```json
{
  "remote": {
    "hostname": "your-server.university.edu",
    "username": "your_username", 
    "key_file": "~/.ssh/id_rsa",
    "port": 22
  }
}
```

### 3. Run Automated Workflow
```bash
# Basic workflow (uses prep_jobs.sh, monitors for 24h)
./auto_workflow.sh

# Custom workflow
./auto_workflow.sh glide_docking_prep_jobs.sh 12

# With specific docking combinations
./auto_workflow.sh "glide_docking_prep_jobs.sh my_docking.json" 48
```

## 🔧 Detailed Setup Guide

### Prerequisites
- **Python 3.6+** with pip
- **SSH access** to remote server
- **Schrodinger license** on remote server

### Step 1: Install Dependencies
```bash
pip3 install -r requirements.txt --user
```

### Step 2: SSH Key Setup (Recommended)
```bash
# Generate SSH key (if you don't have one)
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"

# Copy key to remote server
ssh-copy-id username@your-server.edu

# Test connection
ssh username@your-server.edu "echo 'Connection successful'"
```

### Step 3: Configuration
```bash
# Copy and edit configuration
cp config_remote.json.example config_remote.json
nano config_remote.json
```

**Required Configuration Fields:**
```json
{
  "remote": {
    "hostname": "server.university.edu",    // Required
    "username": "your_username",            // Required  
    "key_file": "~/.ssh/id_rsa",           // Recommended
    "password": null,                       // Alternative to key_file
    "port": 22,                            // Default: 22
    "remote_workspace": "~/",              // Default: ~/
    "timeout": 30                          // Connection timeout
  },
  "jobs": {
    "monitor_interval": 60,                // How often to check job status (seconds)
    "results_directory": "results"         // Where to download results
  }
}
```

## 🎮 Usage Examples

### Basic Job Preparation and Execution
```bash
# Prepare jobs, submit, monitor for 24 hours
./auto_workflow.sh prep_jobs.sh 24
```

### Grid Generation Workflow
```bash
# Generate grids, monitor for 12 hours
./auto_workflow.sh glide_grid_prep_jobs.sh 12
```

### Docking Workflow
```bash
# Run docking with combinations file, monitor for 48 hours
./auto_workflow.sh "glide_docking_prep_jobs.sh docking_combinations.json" 48
```

### Individual Actions
```bash
# Just sync files to remote
python3 remote_sync_manager.py --config config_remote.json --action sync_to_remote --local-paths jobs/ ligands/

# Monitor existing jobs
python3 remote_sync_manager.py --config config_remote.json --action monitor --monitor-hours 12

# Download results only
python3 remote_sync_manager.py --config config_remote.json --action download_results
```

## 📊 Monitoring and Progress Tracking

### Real-time Monitoring
The system provides detailed progress updates:
```
[INFO] 🔄 Syncing 5 items to remote server...
[INFO] 📄 Uploading file: prep_jobs.sh → ~/prep_jobs.sh
[INFO] ✅ Sync to remote completed successfully
[INFO] 🚀 Submitting jobs on remote server...
[INFO] 👀 Starting job monitoring (max wait: 24 hours)
[INFO] 🔄 Starting job 1 of 3: compound_001_docking
[INFO] 🔄 Job completed successfully: compound_001_docking
```

### Log Files
- **Main logs**: `logs/remote_sync_YYYYMMDD_HHMMSS.log`
- **Job execution logs**: `results/job_execution_YYYYMMDD_HHMMSS.log`
- **Individual job logs**: `results/jobs/job_name/job_name.log`

### Progress Indicators
- ✅ Success indicators
- ❌ Error indicators  
- ⚠️ Warning indicators
- 🔄 Progress indicators
- 📊 Statistics

## 🔍 Advanced Usage

### Custom Job Monitoring
```python
# Create custom monitoring script
from remote_sync_manager import RemoteSyncManager

manager = RemoteSyncManager('config_remote.json')
manager.connect()

# Custom monitoring logic
success = manager.monitor_jobs(max_wait_hours=72)

# Custom result processing
if success:
    manager.download_results()
    # Your custom post-processing here
```

### Parallel Job Execution
The system automatically handles:
- **Queue management** - Respects server job limits
- **Resource monitoring** - Checks server load
- **Dependency handling** - Ensures proper job sequencing
- **Error recovery** - Retries failed jobs

### Integration with Existing Workflows
```bash
# Use in shell scripts
if ./auto_workflow.sh prep_jobs.sh 12; then
    echo "Jobs completed successfully"
    # Post-processing commands
else
    echo "Jobs failed"
    # Error handling
fi
```

## 🛠️ Troubleshooting

### Common Issues and Solutions

#### SSH Connection Problems
```bash
# Test SSH connection manually
ssh -vvv username@server.edu

# Check SSH key permissions
chmod 600 ~/.ssh/id_rsa
chmod 644 ~/.ssh/id_rsa.pub

# Regenerate SSH key if needed
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"
```

#### Authentication Failures
1. **SSH Key Issues**:
   ```bash
   ssh-add ~/.ssh/id_rsa
   ssh-copy-id username@server.edu
   ```

2. **Password Authentication**:
   ```json
   {
     "remote": {
       "password": "your_password",
       "key_file": null
     }
   }
   ```

#### Configuration Problems
```bash
# Validate configuration
python3 -c "
import json
with open('config_remote.json') as f:
    config = json.load(f)
print('✅ Configuration is valid JSON')
"

# Test remote connection
python3 remote_sync_manager.py --config config_remote.json --action sync_to_remote --local-paths README.md
```

#### Job Monitoring Issues
1. **Jobs not detected**: Check if job runner script exists
2. **Monitoring timeout**: Increase `monitor_interval` in config
3. **Log file issues**: Verify write permissions on remote server

#### File Transfer Problems
1. **Large files**: Use `rsync` for large ligand/grid files:
   ```bash
   rsync -avz ligands/ username@server:~/ligands/
   ```

2. **Permission errors**: Check directory permissions:
   ```bash
   ssh username@server "chmod 755 ~/ && mkdir -p ~/jobs ~/ligands ~/grids"
   ```

### Debug Mode
Enable verbose logging:
```bash
# Set debug level
export PYTHONPATH=$PYTHONPATH:.
python3 -c "
import logging
logging.basicConfig(level=logging.DEBUG)
# Run your automation command
"
```

## 📈 Performance Optimization

### Network Optimization
```json
{
  "remote": {
    "timeout": 60,           // Increase for slow connections
    "compression": true      // Enable SSH compression
  }
}
```

### File Transfer Optimization
```bash
# Use compression for large files
tar -czf ligands.tar.gz ligands/
scp ligands.tar.gz server:~/
ssh server "tar -xzf ligands.tar.gz"
```

### Job Scheduling Optimization
```json
{
  "jobs": {
    "max_concurrent_jobs": 3,    // Adjust based on server capacity
    "monitor_interval": 30,      // More frequent monitoring
    "batch_size": 5              // Process jobs in batches
  }
}
```

## 🔒 Security Considerations

### SSH Security
- **Use SSH keys** instead of passwords
- **Restrict SSH access** to specific IP addresses
- **Use non-standard SSH ports** if required by your institution

### Configuration Security
- **Never commit** `config_remote.json` to git
- **Use environment variables** for sensitive data:
  ```bash
  export REMOTE_PASSWORD="your_password"
  ```

### File Permissions
```bash
# Secure configuration file
chmod 600 config_remote.json

# Secure SSH keys
chmod 600 ~/.ssh/id_rsa
chmod 644 ~/.ssh/id_rsa.pub
```

## 🎯 Best Practices

### Project Organization
```
project/
├── ligands/                    # Input ligands
├── grids/                      # Input grids  
├── jobs/                       # Job definitions
├── results/                    # Downloaded results
│   ├── jobs/                   # Job outputs
│   ├── logs/                   # Execution logs
│   └── analysis/               # Post-processing
└── scripts/                    # Custom scripts
```

### Workflow Best Practices
1. **Test locally first** - Validate job scripts before automation
2. **Start small** - Begin with a few jobs before scaling up
3. **Monitor regularly** - Check logs even with automation
4. **Backup results** - Git commit successful results
5. **Document parameters** - Keep track of successful configurations

### Resource Management
```json
{
  "jobs": {
    "max_concurrent_jobs": 5,     // Don't overwhelm the server
    "timeout": 7200,              // 2 hours per job
    "retry_attempts": 3,          // Retry failed jobs
    "cleanup_temp_files": true    // Clean up after completion
  }
}
```

## 🔄 Integration with Git

### Automatic Result Commits
```bash
# Add post-processing script
cat > post_process.sh << 'EOF'
#!/bin/bash
if [ -d "results/jobs" ]; then
    git add results/
    git commit -m "Automated job results $(date)"
    git push origin main
fi
EOF
```

### Branch Strategy
```bash
# Create feature branch for new experiments
git checkout -b experiment_001
./auto_workflow.sh glide_docking_prep_jobs.sh 24

# Merge successful experiments
git checkout main
git merge experiment_001
```

## 🚀 Future Enhancements

### Planned Features
- **Web dashboard** for job monitoring
- **Email notifications** when jobs complete
- **Integration with job schedulers** (SLURM, PBS)
- **Automatic result analysis** and report generation
- **Multi-server support** for load balancing

### Contributing
To add new features:
1. Fork the repository
2. Create a feature branch
3. Add your enhancements to `remote_sync_manager.py`
4. Test thoroughly
5. Submit a pull request

## 📞 Support and Help

### Getting Help
1. **Check logs** in `logs/` directory
2. **Review this documentation**
3. **Test individual components** using the Python script directly
4. **Check your server's job scheduler** documentation

### Common Commands
```bash
# View recent logs
tail -f logs/remote_sync_*.log

# Check job status on remote server
ssh username@server "jobcontrol -list"

# Manual file sync
python3 remote_sync_manager.py --config config_remote.json --action sync_to_remote --local-paths jobs/

# Emergency job cancellation
ssh username@server "pkill -f glide"
```

---

## 🎉 Success! 

Once set up, you now have a **fully automated Schrodinger workflow** that:
- ✅ Eliminates manual file transfers
- ✅ Provides real-time job monitoring  
- ✅ Automatically downloads results
- ✅ Scales to hundreds of jobs
- ✅ Reduces errors and saves hours of work

**Ready to start?** Run: `./setup_automation.sh` 