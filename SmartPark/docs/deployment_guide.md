# SmartPark AWS Deployment Guide (Primary Region: `ap-southeast-1`)

## 1. Network & Security Group Setup (VPC)

Create a VPC in Singapore (`ap-southeast-1`) with:
- 2 Public Subnets (for the Application Load Balancer)
- 2 Private Application Subnets (for EC2 Auto Scaling instances)
- 2 Private Database Subnets (for Amazon RDS MySQL Subnet Group)

Security Groups:
- `sg-smartpark-alb`: Inbound `80`/`443` from `0.0.0.0/0` (or restricted sensor/client ranges).
- `sg-smartpark-ec2`: Inbound `80` (Nginx) **only** from `sg-smartpark-alb`.
- `sg-smartpark-rds`: Inbound `3306` **only** from `sg-smartpark-ec2`. Public accessibility = **No**.

> **Important Networking Note (No NAT Gateway):** Because NAT Gateway is excluded, EC2 instances in private subnets will not have unrestricted outbound internet access. Build a golden EC2 AMI in advance with Python 3, `python3-venv`, Nginx, and installed `requirements.txt` packages before launching the Auto Scaling Group.

## 2. Database Setup (Amazon RDS MySQL)

1. Provision an RDS MySQL 8.0 instance in the private DB subnet group.
2. Connect from an authorized bastion/admin path and run `database/schema.sql` (or `flask db upgrade` from the backend directory).
3. Verify schema creation and optionally run `python seed.py` for initial demonstration records (never use demo passwords in production).

## 3. Backend Deployment (EC2 + Gunicorn + Nginx)

1. Copy repository files to `/opt/smartpark` inside the EC2 AMI / instance.
2. Create `/opt/smartpark/backend/.env` from `backend/.env.example` with production `SECRET_KEY`, `JWT_SECRET_KEY`, RDS endpoint credentials, `FRONTEND_URL`, and SMTP configuration.
3. Run:
   ```bash
   sudo bash /opt/smartpark/deployment/scripts/install_dependencies.sh
   sudo bash /opt/smartpark/deployment/scripts/start_server.sh
   ```
4. Configure ALB Target Group health check path to `/api/health` (HTTP `200`).
5. Attach an Auto Scaling scaling policy on EC2 CPU utilization (e.g., target tracking at 65% CPU).

## 4. Frontend Deployment (Amazon S3)

1. Set `VITE_API_BASE_URL=https://<primary-alb-dns>/api` in `frontend/.env`.
2. Build static assets:
   ```bash
   cd frontend
   npm ci
   npm run build
   ```
3. Upload `frontend/dist/` to the primary S3 bucket and enable Static Website Hosting (`index.html` for both index and error document to support React Router client-side routing).

> **S3 Static Website Limitation:** Without Amazon CloudFront, standard S3 static website hosting serves traffic over **HTTP** (not HTTPS). Keep API and sensor ingestion endpoints on the ALB over HTTPS.

## 5. Direct Gmail SMTP & CloudWatch Monitoring

- Both Ubuntu EC2 instances behind the ALB must run the identical Flask codebase and share the exact same `/opt/smartpark/backend/.env` configuration (never committed to GitHub) for RDS MySQL, `AADHAAR_ENCRYPTION_KEY` (generated via `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`), `SECRET_KEY`, `JWT_SECRET_KEY`, and Gmail SMTP (`SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `MAIL_USE_TLS=true`, `SMTP_USERNAME`, `SMTP_PASSWORD`).
- Ensure the EC2 instances have outbound TCP `587` access to `smtp.gmail.com` for direct SMTP delivery.
- Configure CloudWatch Alarms for:
  - ALB `HTTPCode_Target_5XX_Count` and `UnHealthyHostCount`
  - EC2 `CPUUtilization`
  - RDS `DatabaseConnections`, `FreeStorageSpace`, and `CPUUtilization`
