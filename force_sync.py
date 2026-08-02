from app.database import engine, Base
from app.models import Booking

print('Sending create command to MySQL...')
try:
    Base.metadata.create_all(bind=engine)
    print('? SUCCESS: Tables created!')
except Exception as e:
    print(f'? ERROR: {e}')
