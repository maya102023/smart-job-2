# create_tables.py
from app import create_app, db

# Create Flask app
app = create_app()

# Optional: create an app context so you can use db commands
with app.app_context():
    # No need for db.create_all() anymore
    # Flask-Migrate will handle table creation and updates
    print("App is ready for migrations. Use 'flask db migrate' and 'flask db upgrade'.")