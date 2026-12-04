# SmartPark Cloud Architecture

## Overview

SmartPark is a cloud-native smart parking occupancy, guidance, and reservation platform built on an approved AWS service footprint with a React SPA frontend, Python Flask REST API backend, and Amazon RDS MySQL database.

## Approved AWS Services

Only the following AWS services are used in this architecture:

- **Amazon VPC** (public and private subnets across multiple Availability Zones)
- **Application Load Balancer (ALB)** in public subnets
- **Amazon EC2 & EC2 Auto Scaling** for Flask + Gunicorn + Nginx application servers
- **Amazon RDS MySQL** in private database subnets
- **Amazon S3** for React static website hosting
- **Amazon CloudWatch** for infrastructure metrics, logs, and alarms
- **AWS IAM & Security Groups** for least-privilege access control

**Excluded Services (Not Used):** Route 53, CloudFront, API Gateway, NAT Gateway, AWS Lambda, Amazon SQS, Amazon Kinesis, Amazon SNS.

## Request & Data Flow

```text
Driver / Admin / Operator Browser
   │
   ├── Static UI (HTTP via S3 Website Endpoint) ──► Amazon S3 Bucket
   │
   └── REST API + 5s Polling (HTTPS) ──► Application Load Balancer (Public Subnets)
                                               │
Sensor Simulator / Edge Gateways               ▼
   └── POST /api/sensors/events (HTTPS) ──► EC2 Instances (2x Ubuntu: Nginx -> Gunicorn -> Flask)
                                               │
                                               ├──► Amazon RDS MySQL (Private Subnet)
                                               │
                                               └──► Gmail SMTP (smtp.gmail.com:587 TLS)
```

## Near-Real-Time Occupancy Model

SmartPark provides **near-real-time parking updates** using periodic REST API polling from the React frontend (default interval: `5000 ms`, configurable via `VITE_POLL_INTERVAL`) backed by transactional MySQL updates from `POST /api/sensors/events`. This design deliberately avoids WebSockets or managed streaming services (Kinesis/SQS).

## Security & Network Boundaries

1. **ALB Security Group**: Allows inbound HTTP/HTTPS from clients and sensor gateways.
2. **EC2 Security Group**: Allows inbound application traffic strictly from the ALB security group, and outbound TCP `587` (TLS) for direct Gmail SMTP delivery.
3. **RDS Security Group**: Allows MySQL (TCP `3306`) strictly from the EC2 security group; public access is disabled.
4. **Direct Gmail SMTP on EC2**: Flask sends OTPs, welcome emails, reservation notifications, and sensor alerts directly via `smtp.gmail.com:587` (`MAIL_USE_TLS=true`) using Gmail App Passwords configured in `backend/.env` on both EC2 instances.
5. **S3 Static Website Limitation**: Because Amazon CloudFront is excluded, standard S3 static website endpoints serve HTTP rather than HTTPS. Client API calls and sensor ingestion communicate with the ALB over HTTPS when an ACM certificate is attached to the ALB listener.
