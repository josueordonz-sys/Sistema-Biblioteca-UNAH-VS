from conexion import db
from datetime import date

from conexion import db
from datetime import date


class Usuario(db.Model):
    __tablename__ = 'Usuario'

    Id_usuario = db.Column(db.Integer, primary_key=True)
    primer_nombre = db.Column(db.String(50), nullable=True)
    segundo_nombre = db.Column(db.String(50), nullable=True)
    primer_apellido = db.Column(db.String(50), nullable=True)
    segundo_apellido = db.Column(db.String(50), nullable=True)

    numero_cuenta = db.Column(db.String(20), unique=True, nullable=False)
    correo_institucional = db.Column(db.String(100), unique=True, nullable=False)

    codigo_carrera = db.Column(
        db.String(10),
        db.ForeignKey('Carrera.codigo_carrera'),
        nullable=False
    )

    carrera = db.relationship('Carrera', backref='usuarios')

    fecha_registro = db.Column(db.Date, nullable=False)
    estado = db.Column(db.String(20), nullable=False)
    rol = db.Column(db.String(20), nullable=False)
    contraseña = db.Column(db.String(255), nullable=False)


class Carrera(db.Model):
    __tablename__ = 'Carrera'

    codigo_carrera = db.Column(
        db.String(10),
        primary_key=True
    )

    nombre_carrera = db.Column(
        db.String(150),
        nullable=False
    )