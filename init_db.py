from app import create_app, db
from app.models import User

# Create a Flask application context
app = create_app()
with app.app_context():
    # Drop all tables if they exist (for a fresh start) and then create them
    db.drop_all()
    db.create_all()

    # Check if the admin user already exists
    if User.query.filter_by(username='admin').first() is None:
        # Create an admin user
        admin_user = User(username='admin', email='admin@example.com', role='admin')
        admin_user.set_password('admin123')  # Set a secure password
        db.session.add(admin_user)
        db.session.commit()
        print('Admin user created successfully!')
    else:
        print('Admin user already exists.')

    print('Database initialized!')
