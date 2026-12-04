from app.routes.auth import auth_bp
from app.routes.users import users_bp
from app.routes.parking import parking_bp
from app.routes.sensors import sensors_bp
from app.routes.reservations import reservations_bp
from app.routes.dashboard import dashboard_bp
from app.routes.notifications import notifications_bp
from app.routes.reports import analytics_bp

all_blueprints = [
    auth_bp,
    users_bp,
    parking_bp,
    sensors_bp,
    reservations_bp,
    dashboard_bp,
    notifications_bp,
    analytics_bp,
]
