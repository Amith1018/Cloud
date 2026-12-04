# SmartPark Two-Region Manual Disaster Recovery Runbook

## Region Roles

- **Primary Region**: Singapore (`ap-southeast-1`)
  - Active S3 static website bucket
  - Active Application Load Balancer (ALB)
  - Active EC2 Auto Scaling Group
  - Primary Amazon RDS MySQL instance
  - AWS Lambda notification functions & CloudWatch Alarms

- **Secondary DR Region**: Asia Pacific (Mumbai) (`ap-south-1`)
  - S3 frontend backup bucket (synced build assets)
  - Standby EC2 backend deployment (pre-baked AMI, stopped until failover)
  - RDS cross-region snapshot recovery target
  - Lambda deployment packages ready with `ap-south-1` configuration

## Failover Policy

SmartPark implements **manual disaster recovery**. Automatic DNS failover is **not** configured because Route 53 and CloudFront are excluded from the approved AWS service list.

**RPO / RTO Notice:** Recovery Point Objective (RPO) and Recovery Time Objective (RTO) depend on your configured RDS snapshot copy frequency and instance launch timings. Measure actual RPO and RTO during scheduled DR drills rather than assuming fixed guarantees.

## Step-by-Step Manual Failover Procedure

1. **Confirm Primary-Region Outage**: Verify via CloudWatch alarms and health checks (`GET /api/health`) that `ap-southeast-1` cannot serve traffic.
2. **Verify Latest RDS Snapshot**: In `ap-south-1`, locate the most recent cross-region automated or manual RDS MySQL snapshot copied from `ap-southeast-1`.
3. **Restore RDS MySQL in `ap-south-1`**: Restore the snapshot into the secondary private DB subnet group using `sg-smartpark-rds-dr`. Note the new RDS endpoint hostname.
4. **Activate Secondary EC2 Backend**: Start the standby EC2 instances (or scale up the standby Auto Scaling Group) behind the `ap-south-1` ALB.
5. **Update Backend Environment Variables**: Update `/opt/smartpark/backend/.env` with the restored `ap-south-1` RDS endpoint (`DB_HOST`), `AWS_REGION=ap-south-1`, and `FRONTEND_URL`. Restart Gunicorn:
   ```bash
   sudo bash /opt/smartpark/deployment/scripts/start_server.sh
   ```
6. **Verify Database Connectivity & Health**: Confirm `GET https://<secondary-alb-dns>/api/health` returns HTTP `200` with `"database": "connected"`.
7. **Repoint Frontend API Endpoint**: Rebuild (or update) the frontend bundle with `VITE_API_BASE_URL=https://<secondary-alb-dns>/api` and sync `frontend/dist/` to the `ap-south-1` S3 website bucket.
8. **Verify End-to-End Operations**: Test user login, sensor event ingestion (`POST /api/sensors/events`), live slot availability (`GET /api/parking/availability`), and reservation creation.
9. **Resume Operations**: Direct users and sensor simulator/gateways to the `ap-south-1` S3 website URL and `ap-south-1` ALB DNS endpoint.
