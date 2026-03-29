import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-key-cems'
    MYSQL_HOST = 'gateway01.ap-southeast-1.prod.aws.tidbcloud.com'
    MYSQL_USER = 'ewuvp7nqXF9iqA5.root'
    MYSQL_PASSWORD = 'CTjMm7wYm7IZs1Hz' # Replace with your MySQL password
    MYSQL_DB = 'cems_db'
    
    # Mail settings (to be configured later)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD')
