# SmartPark — Smart Parking Occupancy & Guidance Platform

**Find Your Space. Save Your Time.**

SmartPark is a cloud-native urban parking occupancy monitoring, driver guidance, and reservation platform designed for smart cities. It ingests continuous occupancy updates from parking sensors, enforces conflict-free reservations in MySQL, provides near-real-time availability via periodic REST polling, and includes dedicated portals for **Drivers**, **Parking Operators**, and **Administrators**.

---

## 1. Problem Statement & Proposed Solution

In dense urban centers, drivers spend excessive time and fuel circling for parking spaces while operators lack centralized telemetry. SmartPark solves this by combining:

- **Near-real-time occupancy updates** (5-second React REST polling backed by authenticated sensor ingestion)
- **Visual parking bay maps** (Green = Available, Red = Occupied, Yellow = Reserved, Grey = Out of Service)
- **Conflict-free online reservations** with transactional database checks and status audit trails
- **Role-based portals** for Drivers, Operators (area-scoped), and Administrators
- **SMTP Email OTP verification & notifications** with optional AWS Lambda dispatch
- **Occupancy analytics & CSV exports** using Recharts and real database telemetry
- **Two-region manual Disaster Recovery** (`ap-southeast-1` primary, `ap-south-1` secondary)

---

## 2. Technology Stack

- **Frontend**: React 18, Vite, Tailwind CSS, React Router, Axios, Recharts, Lucide React
- **Backend**: Python 3, Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-JWT-Extended, Flask-CORS, PyMySQL, Gunicorn
- **Database**: Amazon RDS MySQL 8.0 (`database/schema.sql`)
- **AWS Services (Approved Footprint Only)**: VPC (Public/Private Subnets), Application Load Balancer (ALB), EC2 & EC2 Auto Scaling, RDS MySQL, S3, AWS Lambda, CloudWatch, IAM, Security Groups
- **Deployment & CI/CD**: Ubuntu EC2, Nginx, Gunicorn, systemd, Bash scripts, GitHub Actions

> **Excluded AWS Services**: Route 53, CloudFront, API Gateway, NAT Gateway, Amazon SQS, Amazon Kinesis, and Amazon SNS are deliberately **not** used.

---

## 3. Architecture Overview

```text
+-------------------------------------------------------------------+
|                        AWS Region: ap-southeast-1                 |
|                                                                   |
|  [React SPA on S3]  <-- HTTP (S3 Static Website) --> Browser      |
|                                                         |         |
|  [Sensor Simulator / IoT] -- HTTPS --> [ALB (Public)] <-+         |
|                                             |                     |
|                                  [EC2 Auto Scaling (Private)]     |
|                                    Nginx -> Gunicorn -> Flask     |
|                                        |               |          |
|                         [RDS MySQL (Private DB)]   [AWS Lambda]   |
|                                                     (SMTP :587)   |
+-------------------------------------------------------------------+
```

---

## 4. Project Structure

```text
SmartPark/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── charts/
│   │   │   ├── common/
│   │   │   ├── layout/
│   │   │   └── parking/
│   │   ├── context/
│   │   ├── hooks/
│   │   ├── pages/
│   │   │   ├── admin/
│   │   │   ├── auth/
│   │   │   ├── driver/
│   │   │   ├── errors/
│   │   │   ├── operator/
│   │   │   └── public/
│   │   ├── services/
│   │   ├── styles/
│   │   └── utils/
│   ├── package.json
│   ├── vite.config.js
│   └── .env.example
├── backend/
│   ├── app/
│   │   ├── middleware/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── extensions.py
│   ├── migrations/
│   ├── simulator/
│   │   ├── config.json
│   │   └── sensor_simulator.py
│   ├── tests/
│   ├── requirements.txt
│   ├── run.py
│   ├── seed.py
│   └── .env.example
├── lambda/
│   ├── otp/handler.py
│   ├── email_notification/handler.py
│   └── event_notification/handler.py
├── database/
│   └── schema.sql
├── deployment/
│   ├── nginx.conf
│   ├── gunicorn.service
│   ├── appspec.yml
│   └── scripts/
│       ├── install_dependencies.sh
│       ├── start_server.sh
│       └── stop_server.sh
├── .github/workflows/
│   ├── frontend.yml
│   └── backend.yml
├── docs/
│   ├── architecture.md
│   ├── api_documentation.md
│   ├── database_design.md
│   ├── deployment_guide.md
│   └── disaster_recovery.md
└── README.md
```

---

## 5. Local Setup & Running Instructions

### Database Setup (MySQL 8.0)

1. Ensure MySQL 8.0 is running locally and create the schema:
   ```bash
   mysql -u root -p < database/schema.sql
   ```
2. Or use Flask-Migrate after configuring `backend/.env`:
   ```bash
   cd backend
   flask db upgrade
   ```

### Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

python -m pip install -r requirements.txt
cp .env.example .env
# Edit backend/.env with your DB credentials, secrets, and Gmail App Password

# Seed development-only demo data (5 areas, 30 slots, 30 sensors, demo users):
python seed.py

# Reset ONLY demo records later:
python seed.py --reset-demo

# Run development API server:
python run.py
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173`.

### SMTP Email Configuration

Configure Gmail SMTP using a **Gmail App Password** (never your primary account password) in `backend/.env`:

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-app-email@gmail.com
SMTP_PASSWORD=your-16-char-app-password
MAIL_DEFAULT_SENDER=your-app-email@gmail.com
MAIL_USE_TLS=true
```

### Python Sensor Simulator

Run `python seed.py` first so `backend/simulator/sensors_manifest.json` is generated, then launch the simulator:

```bash
cd backend
# Demonstrate 10 sensors every 3 seconds:
python simulator/sensor_simulator.py --sensors 10 --interval 3

# Demonstrate 50 or 100 simulated nodes:
python simulator/sensor_simulator.py --sensors 50 --interval 2
python simulator/sensor_simulator.py --sensors 100 --interval 2
```

> **Note:** The simulator is a demonstration and load-testing tool, not a production IoT hardware network.

---

## 6. Development Demo Accounts (Local/Demo Only)

Created by `python seed.py` (never use these credentials in production):

| Role | Email | Default Dev Password |
|---|---|---|
| Admin | `admin@smartpark.demo` | `Admin@SmartPark2026!` |
| Operator 1 | `operator1@smartpark.demo` | `Operator@SmartPark2026!` |
| Operator 2 | `operator2@smartpark.demo` | `Operator@SmartPark2026!` |
| Driver 1 | `driver1@smartpark.demo` | `Driver@SmartPark2026!` |

---

## 7. Testing

### Backend Tests & Linting

```bash
cd backend
python -m pytest -v
python -m flake8 app simulator seed.py run.py --max-line-length=115 --ignore=E501,W503
```

### Frontend Tests, Linting & Production Build

```bash
cd frontend
npm run lint
npm test
npm run build
```

---

## 8. Documentation Index

- [Architecture Overview](docs/architecture.md)
- [REST API Reference](docs/api_documentation.md)
- [Database Design](docs/database_design.md)
- [AWS Deployment Guide](docs/deployment_guide.md)
- [Two-Region Disaster Recovery](docs/disaster_recovery.md)
