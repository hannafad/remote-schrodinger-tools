#!/usr/bin/env python3
"""
Remote Schrodinger Job Sync Manager

Automates the workflow of:
1. Syncing local changes to remote server
2. Submitting jobs on remote server
3. Monitoring job completion
4. Downloading results back to local system
5. Committing results to git

Usage:
    python remote_sync_manager.py --config config.json --action sync_and_run
    python remote_sync_manager.py --config config.json --action monitor
    python remote_sync_manager.py --config config.json --action download_results
"""

import json
import os
import sys
import time
import subprocess
import argparse
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import paramiko
from scp import SCPClient
import threading

@dataclass
class RemoteConfig:
    """Configuration for remote server connection"""
    hostname: str
    username: str
    key_file: Optional[str] = None
    password: Optional[str] = None
    port: int = 22
    remote_workspace: str = "~/"
    timeout: int = 30

@dataclass
class JobConfig:
    """Configuration for job management"""
    jobs_directory: str = "jobs"
    ligands_directory: str = "ligands" 
    grids_directory: str = "grids"
    results_directory: str = "results"
    monitor_interval: int = 60
    max_concurrent_jobs: int = 5

class RemoteSyncManager:
    """Manages synchronization and job execution with remote Schrodinger server"""
    
    def __init__(self, config_file: str):
        self.config_file = config_file
        self.config = self._load_config()
        self.remote_config = self._parse_remote_config()
        self.job_config = self._parse_job_config()
        
        # Setup logging
        self._setup_logging()
        
        # SSH connection
        self.ssh_client = None
        self.scp_client = None
        
        # Job tracking
        self.active_jobs = {}
        self.completed_jobs = []
        self.failed_jobs = []
        
    def _load_config(self) -> Dict:
        """Load configuration from JSON file"""
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.error(f"Configuration file not found: {self.config_file}")
            sys.exit(1)
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in config file: {e}")
            sys.exit(1)
    
    def _parse_remote_config(self) -> RemoteConfig:
        """Parse remote server configuration"""
        remote_section = self.config.get('remote', {})
        
        if not remote_section.get('hostname'):
            self.logger.error("Remote hostname not specified in config")
            sys.exit(1)
            
        return RemoteConfig(
            hostname=remote_section['hostname'],
            username=remote_section['username'],
            key_file=remote_section.get('key_file'),
            password=remote_section.get('password'),
            port=remote_section.get('port', 22),
            remote_workspace=remote_section.get('remote_workspace', '~/'),
            timeout=remote_section.get('timeout', 30)
        )
    
    def _parse_job_config(self) -> JobConfig:
        """Parse job management configuration"""
        jobs_section = self.config.get('jobs', {})
        
        return JobConfig(
            jobs_directory=jobs_section.get('directory', 'jobs'),
            ligands_directory=self.config.get('ligands', {}).get('directory', 'ligands'),
            grids_directory=self.config.get('grids', {}).get('directory', 'grids'),
            results_directory=jobs_section.get('results_directory', 'results'),
            monitor_interval=jobs_section.get('monitor_interval', 60),
            max_concurrent_jobs=jobs_section.get('max_concurrent_jobs', 5)
        )
    
    def _setup_logging(self):
        """Setup logging configuration"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"remote_sync_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler(sys.stdout)
            ]
        )
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Remote Sync Manager started. Log file: {log_file}")
    
    def connect(self) -> bool:
        """Establish SSH connection to remote server"""
        try:
            self.logger.info(f"Connecting to {self.remote_config.username}@{self.remote_config.hostname}:{self.remote_config.port}")
            
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            connect_kwargs = {
                'hostname': self.remote_config.hostname,
                'username': self.remote_config.username,
                'port': self.remote_config.port,
                'timeout': self.remote_config.timeout
            }
            
            if self.remote_config.key_file:
                connect_kwargs['key_filename'] = self.remote_config.key_file
            elif self.remote_config.password:
                connect_kwargs['password'] = self.remote_config.password
            else:
                self.logger.error("No authentication method specified (key_file or password)")
                return False
                
            self.ssh_client.connect(**connect_kwargs)
            self.scp_client = SCPClient(self.ssh_client.get_transport())
            
            self.logger.info("✅ Successfully connected to remote server")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to connect to remote server: {e}")
            return False
    
    def disconnect(self):
        """Close SSH connection"""
        if self.scp_client:
            self.scp_client.close()
        if self.ssh_client:
            self.ssh_client.close()
        self.logger.info("Disconnected from remote server")
    
    def execute_remote_command(self, command: str, working_dir: str = None) -> Tuple[int, str, str]:
        """Execute command on remote server"""
        if working_dir:
            command = f"cd {working_dir} && {command}"
            
        try:
            stdin, stdout, stderr = self.ssh_client.exec_command(command)
            exit_code = stdout.channel.recv_exit_status()
            stdout_text = stdout.read().decode()
            stderr_text = stderr.read().decode()
            
            return exit_code, stdout_text, stderr_text
            
        except Exception as e:
            self.logger.error(f"Failed to execute remote command: {e}")
            return 1, "", str(e)
    
    def sync_to_remote(self, local_paths: List[str], remote_path: str = None) -> bool:
        """Sync local files/directories to remote server"""
        if not remote_path:
            remote_path = self.remote_config.remote_workspace
            
        try:
            self.logger.info(f"🔄 Syncing {len(local_paths)} items to remote server...")
            
            for local_path in local_paths:
                local_path = Path(local_path)
                
                if not local_path.exists():
                    self.logger.warning(f"⚠ Local path does not exist: {local_path}")
                    continue
                
                remote_target = f"{remote_path}/{local_path.name}"
                
                if local_path.is_file():
                    self.logger.info(f"  📄 Uploading file: {local_path} → {remote_target}")
                    self.scp_client.put(str(local_path), remote_target)
                elif local_path.is_dir():
                    self.logger.info(f"  📁 Uploading directory: {local_path} → {remote_target}")
                    self.scp_client.put(str(local_path), remote_target, recursive=True)
            
            self.logger.info("✅ Sync to remote completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to sync to remote: {e}")
            return False
    
    def sync_from_remote(self, remote_paths: List[str], local_path: str = ".") -> bool:
        """Sync files/directories from remote server to local"""
        try:
            self.logger.info(f"🔄 Syncing {len(remote_paths)} items from remote server...")
            
            local_target = Path(local_path)
            local_target.mkdir(exist_ok=True)
            
            for remote_path in remote_paths:
                # Get the basename for local file naming
                path_parts = remote_path.rstrip('/').split('/')
                local_file = local_target / path_parts[-1]
                
                self.logger.info(f"  📥 Downloading: {remote_path} → {local_file}")
                
                try:
                    self.scp_client.get(remote_path, str(local_file), recursive=True)
                except Exception as e:
                    self.logger.warning(f"⚠ Failed to download {remote_path}: {e}")
                    continue
                    
            self.logger.info("✅ Sync from remote completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to sync from remote: {e}")
            return False
    
    def prepare_remote_environment(self) -> bool:
        """Setup remote environment for job execution"""
        try:
            self.logger.info("🔧 Preparing remote environment...")
            
            # Check if setup script exists and source it
            cmd = "test -f setup_schrodinger.sh && echo 'setup script found' || echo 'setup script missing'"
            exit_code, stdout, stderr = self.execute_remote_command(cmd)
            
            if "setup script found" not in stdout:
                self.logger.error("❌ setup_schrodinger.sh not found on remote server")
                return False
            
            # Make scripts executable
            cmd = "chmod +x *.sh"
            exit_code, stdout, stderr = self.execute_remote_command(cmd)
            
            if exit_code != 0:
                self.logger.warning(f"⚠ chmod command had issues: {stderr}")
            
            # Create necessary directories
            directories = [
                self.job_config.jobs_directory,
                self.job_config.ligands_directory,
                self.job_config.grids_directory,
                self.job_config.results_directory
            ]
            
            for directory in directories:
                cmd = f"mkdir -p {directory}"
                self.execute_remote_command(cmd)
            
            self.logger.info("✅ Remote environment prepared")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Failed to prepare remote environment: {e}")
            return False
    
    def submit_jobs(self, job_script: str = None) -> bool:
        """Submit jobs for execution on remote server"""
        try:
            self.logger.info("🚀 Submitting jobs on remote server...")
            
            # First setup Schrodinger environment
            setup_cmd = "source setup_schrodinger.sh"
            exit_code, stdout, stderr = self.execute_remote_command(setup_cmd)
            
            if exit_code != 0:
                self.logger.error(f"❌ Failed to setup Schrodinger environment: {stderr}")
                return False
            
            # Find the most recent job runner script if not specified
            if not job_script:
                cmd = "ls -t run-*-jobs_*.sh 2>/dev/null | head -1"
                exit_code, stdout, stderr = self.execute_remote_command(cmd)
                
                if exit_code != 0 or not stdout.strip():
                    self.logger.error("❌ No job runner script found. Run job preparation first.")
                    return False
                
                job_script = stdout.strip()
            
            self.logger.info(f"📋 Using job script: {job_script}")
            
            # Submit jobs in background and log to file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            log_file = f"job_execution_{timestamp}.log"
            
            cmd = f"nohup bash -c 'source setup_schrodinger.sh && ./{job_script}' > {log_file} 2>&1 &"
            exit_code, stdout, stderr = self.execute_remote_command(cmd)
            
            if exit_code == 0:
                self.logger.info(f"✅ Jobs submitted successfully. Monitor with: tail -f {log_file}")
                return True
            else:
                self.logger.error(f"❌ Failed to submit jobs: {stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Error submitting jobs: {e}")
            return False
    
    def monitor_jobs(self, max_wait_hours: int = 24) -> bool:
        """Monitor job execution and completion"""
        self.logger.info(f"👀 Starting job monitoring (max wait: {max_wait_hours} hours)")
        
        start_time = time.time()
        max_wait_seconds = max_wait_hours * 3600
        
        while time.time() - start_time < max_wait_seconds:
            try:
                # Check for recent log files
                cmd = "ls -t job_execution_*.log 2>/dev/null | head -1"
                exit_code, stdout, stderr = self.execute_remote_command(cmd)
                
                if exit_code == 0 and stdout.strip():
                    log_file = stdout.strip()
                    
                    # Check the tail of the log file for completion
                    cmd = f"tail -20 {log_file}"
                    exit_code, stdout, stderr = self.execute_remote_command(cmd)
                    
                    if "Sequential Schrodinger Job Runner" in stdout:
                        # Jobs are running, check for completion indicators
                        if "All jobs completed" in stdout or "Job execution finished" in stdout:
                            self.logger.info("✅ All jobs completed successfully!")
                            return True
                        elif "failed_jobs=" in stdout:
                            # Extract job statistics
                            lines = stdout.split('\n')
                            for line in lines:
                                if 'completed_jobs=' in line or 'failed_jobs=' in line:
                                    self.logger.info(f"📊 {line.strip()}")
                        
                        # Show latest progress
                        latest_lines = stdout.split('\n')[-5:]
                        for line in latest_lines:
                            if line.strip() and ("Job" in line or "Starting" in line or "completed" in line):
                                self.logger.info(f"🔄 {line.strip()}")
                
                # Wait before next check
                time.sleep(self.job_config.monitor_interval)
                
            except KeyboardInterrupt:
                self.logger.info("⚠ Monitoring interrupted by user")
                return False
            except Exception as e:
                self.logger.error(f"❌ Error during monitoring: {e}")
                time.sleep(self.job_config.monitor_interval)
        
        self.logger.warning(f"⏰ Monitoring timeout reached ({max_wait_hours} hours)")
        return False
    
    def download_results(self) -> bool:
        """Download job results from remote server"""
        try:
            self.logger.info("📥 Downloading job results...")
            
            # Create local results directory
            local_results = Path(self.job_config.results_directory)
            local_results.mkdir(exist_ok=True)
            
            # Download jobs directory
            remote_jobs_path = f"{self.remote_config.remote_workspace}/{self.job_config.jobs_directory}"
            
            success = self.sync_from_remote(
                [remote_jobs_path], 
                str(local_results)
            )
            
            if success:
                # Also download log files
                log_files = ["job_execution_*.log", "run-*-jobs_*.sh"]
                for pattern in log_files:
                    try:
                        cmd = f"ls {pattern} 2>/dev/null"
                        exit_code, stdout, stderr = self.execute_remote_command(cmd)
                        
                        if exit_code == 0 and stdout.strip():
                            files = stdout.strip().split('\n')
                            self.sync_from_remote(files, str(local_results))
                    except:
                        continue
                
                self.logger.info(f"✅ Results downloaded to: {local_results}")
                return True
            else:
                return False
                
        except Exception as e:
            self.logger.error(f"❌ Failed to download results: {e}")
            return False
    
    def full_workflow(self, prep_script: str = None, monitor_hours: int = 24) -> bool:
        """Execute the complete workflow: sync, prepare, submit, monitor, download"""
        try:
            self.logger.info("🎯 Starting full automated workflow...")
            
            # Step 1: Connect to remote server
            if not self.connect():
                return False
            
            # Step 2: Sync local files to remote
            local_files = [
                "setup_schrodinger.sh",
                "prep_jobs.sh", 
                "glide_grid_prep_jobs.sh",
                "glide_docking_prep_jobs.sh",
                "config.json"
            ]
            
            # Add job directories if they exist
            for dir_name in [self.job_config.jobs_directory, self.job_config.ligands_directory, self.job_config.grids_directory]:
                if Path(dir_name).exists():
                    local_files.append(dir_name)
            
            if not self.sync_to_remote(local_files):
                return False
            
            # Step 3: Prepare remote environment
            if not self.prepare_remote_environment():
                return False
            
            # Step 4: Run job preparation if specified
            if prep_script:
                self.logger.info(f"🔧 Running job preparation: {prep_script}")
                cmd = f"source setup_schrodinger.sh && ./{prep_script}"
                exit_code, stdout, stderr = self.execute_remote_command(cmd)
                
                if exit_code != 0:
                    self.logger.error(f"❌ Job preparation failed: {stderr}")
                    return False
                
                self.logger.info("✅ Job preparation completed")
            
            # Step 5: Submit jobs
            if not self.submit_jobs():
                return False
            
            # Step 6: Monitor job execution
            if not self.monitor_jobs(monitor_hours):
                self.logger.warning("⚠ Monitoring ended, but jobs may still be running")
            
            # Step 7: Download results
            if not self.download_results():
                return False
            
            self.logger.info("🎉 Full workflow completed successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Workflow failed: {e}")
            return False
        finally:
            self.disconnect()


def main():
    parser = argparse.ArgumentParser(description="Remote Schrodinger Job Sync Manager")
    parser.add_argument('--config', required=True, help='Configuration file path')
    parser.add_argument('--action', choices=[
        'sync_to_remote', 'sync_from_remote', 'submit_jobs', 'monitor', 
        'download_results', 'full_workflow'
    ], required=True, help='Action to perform')
    parser.add_argument('--prep-script', help='Job preparation script to run')
    parser.add_argument('--monitor-hours', type=int, default=24, help='Hours to monitor jobs')
    parser.add_argument('--local-paths', nargs='+', help='Local paths to sync')
    parser.add_argument('--remote-paths', nargs='+', help='Remote paths to sync')
    
    args = parser.parse_args()
    
    # Create manager instance
    manager = RemoteSyncManager(args.config)
    
    try:
        if args.action == 'full_workflow':
            success = manager.full_workflow(args.prep_script, args.monitor_hours)
        else:
            # Connect for individual actions
            if not manager.connect():
                sys.exit(1)
            
            if args.action == 'sync_to_remote':
                if not args.local_paths:
                    print("Error: --local-paths required for sync_to_remote")
                    sys.exit(1)
                success = manager.sync_to_remote(args.local_paths)
                
            elif args.action == 'sync_from_remote':
                if not args.remote_paths:
                    print("Error: --remote-paths required for sync_from_remote")
                    sys.exit(1)
                success = manager.sync_from_remote(args.remote_paths)
                
            elif args.action == 'submit_jobs':
                success = manager.submit_jobs()
                
            elif args.action == 'monitor':
                success = manager.monitor_jobs(args.monitor_hours)
                
            elif args.action == 'download_results':
                success = manager.download_results()
                
            manager.disconnect()
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        print("\n⚠ Operation interrupted by user")
        manager.disconnect()
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        manager.disconnect()
        sys.exit(1)


if __name__ == "__main__":
    main() 