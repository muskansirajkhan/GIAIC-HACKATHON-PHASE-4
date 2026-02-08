# Backup and Recovery Procedures for Todo Chatbot Application

## Table of Contents
1. [Overview](#overview)
2. [Backup Strategy](#backup-strategy)
3. [Database Backup Procedures](#database-backup-procedures)
4. [Application Configuration Backup](#application-configuration-backup)
5. [Kubernetes Resources Backup](#kubernetes-resources-backup)
6. [Recovery Procedures](#recovery-procedures)
7. [Disaster Recovery Plan](#disaster-recovery-plan)
8. [Testing Backup and Recovery](#testing-backup-and-recovery)
9. [Automation Scripts](#automation-scripts)
10. [Monitoring and Alerting](#monitoring-and-alerting)

## Overview

This document outlines the backup and recovery procedures for the Todo Chatbot application. The procedures ensure data integrity, minimize downtime during recovery, and enable rapid restoration of services in case of failures.

### Objectives
- Protect critical application data
- Ensure business continuity
- Minimize data loss during incidents
- Enable quick recovery from failures
- Meet RTO (Recovery Time Objective) and RPO (Recovery Point Objective) requirements

### Scope
This document covers backup and recovery procedures for:
- PostgreSQL database containing user data and application state
- Kubernetes configuration files and secrets
- Application deployment configurations
- Persistent volumes and storage

## Backup Strategy

### RTO and RPO Requirements
- **RTO (Recovery Time Objective)**: 4 hours for non-critical systems, 1 hour for critical systems
- **RPO (Recovery Point Objective)**: 15 minutes for database, 1 hour for configurations

### Backup Types
1. **Database Backups**: Full and incremental backups of PostgreSQL database
2. **Configuration Backups**: Kubernetes manifests, secrets, and configmaps
3. **Application Backups**: Docker images and application artifacts
4. **Infrastructure Backups**: Kubernetes cluster configurations

### Backup Schedule
- **Database Full Backup**: Daily at 2:00 AM UTC
- **Database Incremental Backup**: Every 4 hours during business hours
- **Configuration Backup**: Every 6 hours or after any changes
- **Application Backup**: Performed during deployment pipeline
- **Infrastructure Backup**: Weekly snapshot of cluster state

## Database Backup Procedures

### Manual Database Backup

#### Step 1: Create Database Backup
```bash
# Get the PostgreSQL pod name
POSTGRES_POD=$(kubectl get pods -l app=postgres -n todo-app -o jsonpath='{.items[0].metadata.name}')

# Create a backup of the database
kubectl exec $POSTGRES_POD -n todo-app -- pg_dump -U postgres -d todo_app --no-owner --no-privileges > backup-$(date +%Y%m%d-%H%M%S).sql

# Compress the backup
gzip backup-$(date +%Y%m%d-%H%M%S).sql
```

#### Step 2: Store Backup Securely
```bash
# Copy backup to persistent storage or external location
kubectl cp todo-app/$POSTGRES_POD:/tmp/backup.sql.gz ./backups/backup-$(date +%Y%m%d-%H%M%S).sql.gz

# Or copy to cloud storage (example with AWS S3)
aws s3 cp ./backups/backup-$(date +%Y%m%d-%H%M%S).sql.gz s3://your-backup-bucket/todo-app/db-backups/
```

### Automated Database Backup

#### Step 1: Create Backup CronJob
```yaml
# database-backup-cronjob.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: postgres-backup
  namespace: todo-app
spec:
  schedule: "0 2 * * *"  # Daily at 2 AM UTC
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: postgres-backup
            image: postgres:15
            env:
            - name: PGPASSWORD
              valueFrom:
                secretKeyRef:
                  name: todo-secrets
                  key: postgres_password
            command:
            - /bin/bash
            - -c
            - |
              pg_dump -h postgres-service -U postgres -d todo_app --no-owner --no-privileges | gzip > /backup/backup-$(date +%Y%m%d-%H%M%S).sql.gz
              # Upload to external storage (implementation depends on your storage solution)
            volumeMounts:
            - name: backup-storage
              mountPath: /backup
          volumes:
          - name: backup-storage
            persistentVolumeClaim:
              claimName: backup-pvc
          restartPolicy: OnFailure
```

#### Step 2: Deploy Backup CronJob
```bash
kubectl apply -f database-backup-cronjob.yaml
```

### Database Backup Verification
```bash
# Verify backup integrity by restoring to temporary database
kubectl exec $POSTGRES_POD -n todo-app -- createdb -U postgres temp_restore_test
kubectl cp backup.sql.gz todo-app/$POSTGRES_POD:/tmp/backup.sql.gz
kubectl exec $POSTGRES_POD -n todo-app -- bash -c "gunzip -c /tmp/backup.sql.gz | psql -U postgres -d temp_restore_test"
kubectl exec $POSTGRES_POD -n todo-app -- dropdb -U postgres temp_restore_test
```

## Application Configuration Backup

### Backup Kubernetes Resources
```bash
# Create directory for configuration backups
mkdir -p ./config-backups/$(date +%Y%m%d)

# Backup all application resources
kubectl get all -n todo-app -o yaml > ./config-backups/$(date +%Y%m%d)/todo-app-resources.yaml

# Backup secrets separately (be careful with sensitive data)
kubectl get secrets -n todo-app -o yaml > ./config-backups/$(date +%Y%m%d)/todo-app-secrets.yaml

# Backup configmaps
kubectl get configmaps -n todo-app -o yaml > ./config-backups/$(date +%Y%m%d)/todo-app-configmaps.yaml

# Backup persistent volume claims
kubectl get pvc -n todo-app -o yaml > ./config-backups/$(date +%Y%m%d)/todo-app-pvcs.yaml

# Backup ingress configurations (if applicable)
kubectl get ingress -n todo-app -o yaml > ./config-backups/$(date +%Y%m%d)/todo-app-ingress.yaml
```

### Automated Configuration Backup Script
```bash
#!/bin/bash
# backup-config.sh

BACKUP_DIR="./config-backups/$(date +%Y%m%d-%H%M%S)"
mkdir -p $BACKUP_DIR

echo "Starting configuration backup..."

# Backup all resources
kubectl get all -n todo-app -o yaml > $BACKUP_DIR/todo-app-all.yaml
kubectl get secrets -n todo-app -o yaml > $BACKUP_DIR/todo-app-secrets.yaml
kubectl get configmaps -n todo-app -o yaml > $BACKUP_DIR/todo-app-configmaps.yaml
kubectl get pvc -n todo-app -o yaml > $BACKUP_DIR/todo-app-pvcs.yaml

# Compress the backup
tar -czf $BACKUP_DIR.tar.gz -C ./config-backups $(basename $BACKUP_DIR)

echo "Configuration backup completed: $BACKUP_DIR.tar.gz"

# Upload to external storage (example with AWS S3)
# aws s3 cp $BACKUP_DIR.tar.gz s3://your-backup-bucket/todo-app/config-backups/
```

## Kubernetes Resources Backup

### Velero Backup Setup (Recommended for Production)
Velero is a tool for backing up and restoring Kubernetes resources and persistent volumes.

#### Step 1: Install Velero
```bash
# Download and install Velero CLI
curl -LO https://github.com/vmware-tanzu/velero/releases/latest/download/velero-linux-amd64.tar.gz
tar -xvf velero-linux-amd64.tar.gz

# Install Velero server components
velero install \
    --provider aws \
    --bucket your-backup-bucket \
    --prefix todo-app \
    --secret-file ./credentials-velero \
    --use-volume-snapshots=false \
    --backup-location-config region=minio,s3ForcePathStyle=true,s3Url=http://minio-service:9000 \
    --snapshot-location-config region=minio
```

#### Step 2: Create Backup Policies
```bash
# Create daily backup schedule
velero create schedule daily-backup \
    --schedule="0 2 * * *" \
    --selector app=todo-app

# Create weekly full backup schedule
velero create schedule weekly-full-backup \
    --schedule="0 1 * * 0" \
    --selector app=todo-app

# Create backup for specific resources only
velero create schedule database-backup \
    --schedule="0 */4 * * *" \
    --selector app=postgres
```

#### Step 3: Verify Backups
```bash
# List all backups
velero get backups

# Check backup status
velero backup describe <backup-name>

# Check backup logs
velero backup logs <backup-name>
```

## Recovery Procedures

### Database Recovery

#### Scenario 1: Recover from Database Backup
```bash
# Step 1: Identify the backup to restore from
ls -la backups/

# Step 2: Get the PostgreSQL pod name
POSTGRES_POD=$(kubectl get pods -l app=postgres -n todo-app -o jsonpath='{.items[0].metadata.name}')

# Step 3: Copy backup to PostgreSQL pod
kubectl cp backup-20231201-020000.sql.gz todo-app/$POSTGRES_POD:/tmp/backup.sql.gz

# Step 4: Restore the database
kubectl exec $POSTGRES_POD -n todo-app -- bash -c "
  gunzip -c /tmp/backup.sql.gz | psql -U postgres -d todo_app
"

# Step 5: Verify the restore
kubectl exec $POSTGRES_POD -n todo-app -- psql -U postgres -d todo_app -c "SELECT COUNT(*) FROM users;"
```

#### Scenario 2: Point-in-Time Recovery (PITR)
If WAL (Write-Ahead Logging) archiving is configured:

```bash
# Step 1: Stop the PostgreSQL service
kubectl scale deployment postgres-deployment -n todo-app --replicas=0

# Step 2: Restore base backup
# (Restore the base backup to the data directory)

# Step 3: Create recovery.conf for PITR
# (Configure recovery settings to recover to specific point in time)

# Step 4: Start PostgreSQL service
kubectl scale deployment postgres-deployment -n todo-app --replicas=1
```

### Application Recovery

#### Scenario 1: Recover from Configuration Backup
```bash
# Step 1: Recreate the namespace
kubectl create namespace todo-app

# Step 2: Restore secrets (be careful with sensitive data)
kubectl apply -f ./config-backups/20231201/todo-app-secrets.yaml

# Step 3: Restore configmaps
kubectl apply -f ./config-backups/20231201/todo-app-configmaps.yaml

# Step 4: Restore persistent volume claims
kubectl apply -f ./config-backups/20231201/todo-app-pvcs.yaml

# Step 5: Restore deployments and services
kubectl apply -f ./config-backups/20231201/todo-app-resources.yaml
```

#### Scenario 2: Recover from Velero Backup
```bash
# List available backups
velero get backups

# Restore from specific backup
velero restore create --from-backup <backup-name>

# Monitor restore progress
velero restore get

# Check restore details
velero restore describe <restore-name>
```

### Complete System Recovery

#### Step 1: Assess Damage
```bash
# Check cluster status
kubectl cluster-info
kubectl get nodes

# Check application namespace
kubectl get all -n todo-app
```

#### Step 2: Restore Infrastructure
```bash
# If cluster is damaged, recreate it
# (Process varies by cloud provider)

# Recreate namespace
kubectl create namespace todo-app
```

#### Step 3: Restore Database
```bash
# Restore database from most recent backup
# (Follow database recovery procedure above)
```

#### Step 4: Restore Application Configuration
```bash
# Restore application configuration from backup
kubectl apply -f ./config-backups/latest/todo-app-resources.yaml
kubectl apply -f ./config-backups/latest/todo-app-secrets.yaml
kubectl apply -f ./config-backups/latest/todo-app-configmaps.yaml
```

#### Step 5: Verify Recovery
```bash
# Wait for all pods to be ready
kubectl wait --for=condition=ready pod -l app=backend -n todo-app --timeout=300s
kubectl wait --for=condition=ready pod -l app=frontend -n todo-app --timeout=300s
kubectl wait --for=condition=ready pod -l app=postgres -n todo-app --timeout=300s

# Test application functionality
kubectl port-forward -n todo-app svc/backend-service 8000:8000 &
curl http://localhost:8000/health
```

## Disaster Recovery Plan

### Disaster Classification
- **Level 1 - Minor**: Single pod failure, service disruption < 1 hour
- **Level 2 - Moderate**: Multiple pod failures, service disruption 1-4 hours
- **Level 3 - Major**: Cluster failure, service disruption 4-24 hours
- **Level 4 - Catastrophic**: Complete infrastructure failure, service disruption > 24 hours

### Response Procedures

#### Level 1 - Minor Disaster
1. **Detection**: Automated monitoring detects issue
2. **Response**: Kubernetes auto-healing restarts failed pods
3. **Verification**: Automated tests confirm service restoration
4. **Documentation**: Record incident in log

#### Level 2 - Moderate Disaster
1. **Detection**: Automated alerts trigger incident response
2. **Assessment**: Determine scope of failure
3. **Action**: 
   - Scale up healthy deployments
   - Restart failed deployments
   - Check logs for root cause
4. **Verification**: Manual testing confirms service restoration
5. **Documentation**: Detailed incident report

#### Level 3 - Major Disaster
1. **Detection**: Critical alert triggers emergency response
2. **Communication**: Notify stakeholders of service disruption
3. **Assessment**: Evaluate cluster and data integrity
4. **Action**:
   - Activate backup cluster if available
   - Restore from latest backup
   - Deploy application to recovered infrastructure
5. **Verification**: Comprehensive testing of all functionality
6. **Communication**: Update stakeholders on recovery progress

#### Level 4 - Catastrophic Disaster
1. **Activation**: Disaster recovery team activated
2. **Assessment**: Complete infrastructure assessment
3. **Action**:
   - Provision new infrastructure in alternate region
   - Restore from most recent backup
   - Reconfigure DNS and networking
4. **Verification**: Full application testing
5. **Communication**: Regular updates to all stakeholders

## Testing Backup and Recovery

### Regular Testing Schedule
- **Database Recovery Test**: Monthly
- **Configuration Recovery Test**: Quarterly
- **Full System Recovery Test**: Semi-annually
- **Disaster Recovery Drill**: Annually

### Database Recovery Test Procedure
```bash
# Step 1: Create test database
TEST_DB_NAME="recovery_test_$(date +%s)"
kubectl exec $POSTGRES_POD -n todo-app -- createdb -U postgres $TEST_DB_NAME

# Step 2: Insert test data
kubectl exec $POSTGRES_POD -n todo-app -- psql -U postgres -d $TEST_DB_NAME -c "CREATE TABLE test_table (id SERIAL PRIMARY KEY, data TEXT); INSERT INTO test_table (data) VALUES ('test data');"

# Step 3: Create backup of test database
kubectl exec $POSTGRES_POD -n todo-app -- pg_dump -U postgres -d $TEST_DB_NAME --no-owner --no-privileges | gzip > test-backup-$(date +%Y%m%d-%H%M%S).sql.gz

# Step 4: Delete test database
kubectl exec $POSTGRES_POD -n todo-app -- dropdb -U postgres $TEST_DB_NAME

# Step 5: Restore from backup
kubectl cp test-backup-$(date +%Y%m%d-%H%M%S).sql.gz todo-app/$POSTGRES_POD:/tmp/test-backup.sql.gz
kubectl exec $POSTGRES_POD -n todo-app -- bash -c "gunzip -c /tmp/test-backup.sql.gz | psql -U postgres -d $TEST_DB_NAME"

# Step 6: Verify data integrity
kubectl exec $POSTGRES_POD -n todo-app -- psql -U postgres -d $TEST_DB_NAME -c "SELECT * FROM test_table;"

# Step 7: Clean up
kubectl exec $POSTGRES_POD -n todo-app -- dropdb -U postgres $TEST_DB_NAME
```

### Configuration Recovery Test Procedure
```bash
# Step 1: Create temporary namespace for testing
kubectl create namespace recovery-test-$(date +%s)

# Step 2: Deploy sample application
kubectl apply -f ./sample-app.yaml -n recovery-test-$(date +%s)

# Step 3: Create backup of configuration
kubectl get all -n recovery-test-$(date +%s) -o yaml > recovery-test-backup.yaml

# Step 4: Delete test namespace
kubectl delete namespace recovery-test-$(date +%s)

# Step 5: Recreate namespace and restore configuration
kubectl create namespace recovery-test-restored
kubectl apply -f recovery-test-backup.yaml -n recovery-test-restored

# Step 6: Verify restoration
kubectl get all -n recovery-test-restored

# Step 7: Clean up
kubectl delete namespace recovery-test-restored
```

## Automation Scripts

### Backup Automation Script
```bash
#!/bin/bash
# automated-backup.sh

set -e

# Configuration
NAMESPACE="todo-app"
BACKUP_DIR="/opt/backups/todo-app"
DATE_STAMP=$(date +"%Y%m%d-%H%M%S")
RETENTION_DAYS=30

# Create backup directory
mkdir -p $BACKUP_DIR/db
mkdir -p $BACKUP_DIR/config

echo "Starting automated backup: $DATE_STAMP"

# Function to backup database
backup_database() {
    echo "Starting database backup..."
    
    # Get PostgreSQL pod name
    POSTGRES_POD=$(kubectl get pods -l app=postgres -n $NAMESPACE -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    
    if [ -z "$POSTGRES_POD" ]; then
        echo "ERROR: Could not find PostgreSQL pod"
        return 1
    fi
    
    # Create database backup
    kubectl exec $POSTGRES_POD -n $NAMESPACE -- pg_dump -U postgres -d todo_app --no-owner --no-privileges | gzip > $BACKUP_DIR/db/backup-$DATE_STAMP.sql.gz
    
    echo "Database backup completed: $BACKUP_DIR/db/backup-$DATE_STAMP.sql.gz"
}

# Function to backup configurations
backup_configurations() {
    echo "Starting configuration backup..."
    
    # Backup all resources
    kubectl get all -n $NAMESPACE -o yaml > $BACKUP_DIR/config/resources-$DATE_STAMP.yaml
    kubectl get secrets -n $NAMESPACE -o yaml > $BACKUP_DIR/config/secrets-$DATE_STAMP.yaml
    kubectl get configmaps -n $NAMESPACE -o yaml > $BACKUP_DIR/config/configmaps-$DATE_STAMP.yaml
    kubectl get pvc -n $NAMESPACE -o yaml > $BACKUP_DIR/config/pvcs-$DATE_STAMP.yaml
    
    # Create compressed archive
    tar -czf $BACKUP_DIR/config/config-backup-$DATE_STAMP.tar.gz -C $BACKUP_DIR/config resources-$DATE_STAMP.yaml secrets-$DATE_STAMP.yaml configmaps-$DATE_STAMP.yaml pvcs-$DATE_STAMP.yaml
    
    # Clean up uncompressed files
    rm $BACKUP_DIR/config/resources-$DATE_STAMP.yaml $BACKUP_DIR/config/secrets-$DATE_STAMP.yaml $BACKUP_DIR/config/configmaps-$DATE_STAMP.yaml $BACKUP_DIR/config/pvcs-$DATE_STAMP.yaml
    
    echo "Configuration backup completed: $BACKUP_DIR/config/config-backup-$DATE_STAMP.tar.gz"
}

# Function to clean old backups
cleanup_old_backups() {
    echo "Cleaning up backups older than $RETENTION_DAYS days..."
    
    find $BACKUP_DIR -name "backup-*.sql.gz" -mtime +$RETENTION_DAYS -delete
    find $BACKUP_DIR -name "config-backup-*.tar.gz" -mtime +$RETENTION_DAYS -delete
    
    echo "Cleanup completed"
}

# Main execution
main() {
    backup_database
    backup_configurations
    cleanup_old_backups
    
    echo "Automated backup completed successfully: $DATE_STAMP"
    
    # Optional: Upload to external storage
    # aws s3 sync $BACKUP_DIR s3://your-backup-bucket/todo-app/backups/
}

# Run main function
main "$@"
```

### Recovery Automation Script
```bash
#!/bin/bash
# automated-recovery.sh

set -e

# Configuration
NAMESPACE="todo-app"
BACKUP_DIR="/opt/backups/todo-app"
RESTORE_TYPE=$1  # db, config, or full
BACKUP_FILE=$2   # Specific backup file to restore

usage() {
    echo "Usage: $0 <db|config|full> <backup-file>"
    echo "Example: $0 db /opt/backups/todo-app/db/backup-20231201-020000.sql.gz"
    exit 1
}

if [ $# -ne 2 ]; then
    usage
fi

if [ ! -f "$BACKUP_FILE" ]; then
    echo "ERROR: Backup file does not exist: $BACKUP_FILE"
    exit 1
fi

echo "Starting automated recovery..."
echo "Recovery type: $RESTORE_TYPE"
echo "Backup file: $BACKUP_FILE"

# Function to restore database
restore_database() {
    echo "Starting database restore..."
    
    # Get PostgreSQL pod name
    POSTGRES_POD=$(kubectl get pods -l app=postgres -n $NAMESPACE -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || echo "")
    
    if [ -z "$POSTGRES_POD" ]; then
        echo "ERROR: Could not find PostgreSQL pod"
        return 1
    fi
    
    # Copy backup file to PostgreSQL pod
    kubectl cp $BACKUP_FILE $NAMESPACE/$POSTGRES_POD:/tmp/restore.sql.gz
    
    # Restore database
    kubectl exec $POSTGRES_POD -n $NAMESPACE -- bash -c "
        echo 'Dropping and recreating database...'
        dropdb -U postgres todo_app || true
        createdb -U postgres todo_app
        
        echo 'Restoring database...'
        gunzip -c /tmp/restore.sql.gz | psql -U postgres -d todo_app
        
        echo 'Granting privileges...'
        psql -U postgres -d todo_app -c 'GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;'
    "
    
    echo "Database restore completed"
}

# Function to restore configurations
restore_configurations() {
    echo "Starting configuration restore..."
    
    # Extract backup archive
    TEMP_DIR=$(mktemp -d)
    tar -xzf $BACKUP_FILE -C $TEMP_DIR
    
    # Apply configurations
    kubectl apply -f $TEMP_DIR/configmaps-*.yaml -n $NAMESPACE
    kubectl apply -f $TEMP_DIR/secrets-*.yaml -n $NAMESPACE
    kubectl apply -f $TEMP_DIR/pvcs-*.yaml -n $NAMESPACE
    kubectl apply -f $TEMP_DIR/resources-*.yaml -n $NAMESPACE
    
    # Clean up
    rm -rf $TEMP_DIR
    
    echo "Configuration restore completed"
}

# Function to perform full recovery
perform_full_recovery() {
    echo "Starting full system recovery..."
    
    # Recreate namespace if needed
    if ! kubectl get namespace $NAMESPACE &> /dev/null; then
        kubectl create namespace $NAMESPACE
    fi
    
    # Restore configurations first
    restore_configurations
    
    # Wait for PostgreSQL to be ready
    echo "Waiting for PostgreSQL to be ready..."
    kubectl wait --for=condition=ready pod -l app=postgres -n $NAMESPACE --timeout=300s
    
    # Restore database
    restore_database
    
    # Restart other deployments to pick up restored data
    kubectl rollout restart deployment/backend-deployment -n $NAMESPACE
    kubectl rollout restart deployment/frontend-deployment -n $NAMESPACE
    
    echo "Full system recovery completed"
}

# Main execution
case $RESTORE_TYPE in
    "db")
        restore_database
        ;;
    "config")
        restore_configurations
        ;;
    "full")
        perform_full_recovery
        ;;
    *)
        echo "ERROR: Invalid restore type. Use db, config, or full."
        usage
        ;;
esac

echo "Automated recovery completed successfully"
```

## Monitoring and Alerting

### Backup Monitoring
```bash
# backup-monitoring.sh - Script to monitor backup status

#!/bin/bash

NAMESPACE="todo-app"
BACKUP_DIR="/opt/backups/todo-app"

# Check if recent backup exists
RECENT_DB_BACKUP=$(find $BACKUP_DIR/db -name "backup-*.sql.gz" -mmin -180 | head -n 1)
RECENT_CONFIG_BACKUP=$(find $BACKUP_DIR/config -name "config-backup-*.tar.gz" -mmin -360 | head -n 1)

ALERT_MESSAGE=""

if [ -z "$RECENT_DB_BACKUP" ]; then
    ALERT_MESSAGE="$ALERT_MESSAGE\nCRITICAL: No recent database backup found (last 3 hours)"
fi

if [ -z "$RECENT_CONFIG_BACKUP" ]; then
    ALERT_MESSAGE="$ALERT_MESSAGE\nWARNING: No recent configuration backup found (last 6 hours)"
fi

if [ -n "$ALERT_MESSAGE" ]; then
    echo -e "Backup Alert:$ALERT_MESSAGE" | mail -s "Todo App Backup Alert" admin@example.com
    exit 1
else
    echo "All backups are up to date"
    exit 0
fi
```

### Kubernetes Monitoring for Backup Jobs
```yaml
# backup-monitoring-rules.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: backup-monitoring
  namespace: monitoring
spec:
  selector:
    matchLabels:
      app: backup-job
  endpoints:
  - port: metrics
    interval: 30s
---
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: backup-alerts
  namespace: monitoring
spec:
  groups:
  - name: backup.rules
    rules:
    - alert: BackupJobFailed
      expr: kube_job_status_failed{job_name=~"postgres-backup.*"} > 0
      for: 5m
      labels:
        severity: critical
      annotations:
        summary: "Backup job failed"
        description: "The backup job {{ $labels.job_name }} has failed in namespace {{ $labels.namespace }}"
    
    - alert: BackupJobNotRunning
      expr: time() - kube_job_status_start_time{job_name=~"postgres-backup.*"} > 3600
      for: 10m
      labels:
        severity: warning
      annotations:
        summary: "Backup job not running"
        description: "The backup job {{ $labels.job_name }} hasn't started in the last hour"
```

## Conclusion

These backup and recovery procedures provide a comprehensive framework for protecting the Todo Chatbot application against data loss and service disruptions. Regular testing and updating of these procedures is essential to ensure they remain effective as the application evolves.

Remember to:
- Regularly test backup and recovery procedures
- Keep backup retention policies aligned with business requirements
- Monitor backup jobs for failures
- Secure backup data appropriately
- Train team members on recovery procedures