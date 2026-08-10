from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()  

class Server(db.Model):
    __tablename__ = "servers"

    id =db.Column(db.Integer, primary_key=True)
    ip =db.Column(db.String(15), unique=True, nullable=False)

    daily_check = db.relationship(
    "Dailycheck",
    backref="server"
    )

    statuses =db.relationship(
        "Serverstatus",
        backref="server",
        lazy=True,
        cascade="all, delete-orphan"
    )
    def to_dict(self):
        return {
            'id': self.id,
            'ip': self.ip
        }
    
class Dailycheck(db.Model):
    __tablename__="daily_check"
     
    id =db.Column(db.Integer, primary_key=True)
    check =db.Column(db.Boolean)
    status =db.Column(db.Boolean)
    date =db.Column(db.Date)
    server_id = db.Column(
        db.Integer,
        db.ForeignKey("servers.id"),
        nullable=False
    )

class Serverstatus(db.Model):
    __tablename__="server_status"

    id = db.Column(db.Integer, primary_key=True)

    server_id = db.Column(
        db.Integer,
        db.ForeignKey("servers.id"),
        nullable=False
    )
    cpu = db.Column(db.Float)
    ram = db.Column(db.Float)
    time = db.Column(db.DateTime, default=datetime.utcnow)
    def to_dict(self):
        return {
            'id': self.id,
            'server_id': self.server_id,
            'cpu': self.cpu or 0,
            'ram': self.ram or 0,
            'time': self.time.isoformat() if self.time else None
        }

class Users(db.Model):
    __tablenmame__="users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), nullable=False)
    password = db.Column(db.String(30), nullable=False)
    email =db.Column(db.String(40), nullable=False)
    role = db.Column(db.String(30), nullable=False)
