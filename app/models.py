from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager
from app.extensions import db
# ... resto del código igualx

import json

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    avatar = db.Column(db.String(200), default='default.png')
    
    # Estadísticas generales
    nivel = db.Column(db.Integer, default=1)
    puntos = db.Column(db.Integer, default=0)
    estrellas = db.Column(db.Integer, default=0)
    experiencia = db.Column(db.Integer, default=0)
    
    # Rachas
    racha_actual = db.Column(db.Integer, default=0)
    mejor_racha = db.Column(db.Integer, default=0)
    ultima_practica = db.Column(db.DateTime)
    
    # Contadores
    practicas_completadas = db.Column(db.Integer, default=0)
    ejercicios_acertados = db.Column(db.Integer, default=0)
    ejercicios_totales = db.Column(db.Integer, default=0)
    tiempo_total = db.Column(db.Float, default=0)  # en segundos
    
    # Logros
    medallas_oro = db.Column(db.Integer, default=0)
    medallas_plata = db.Column(db.Integer, default=0)
    medallas_bronce = db.Column(db.Integer, default=0)
    medallas_platino = db.Column(db.Integer, default=0)
    
    # Relaciones
    progreso_ejercicios = db.relationship('ProgresoEjercicio', backref='usuario', lazy='dynamic')
    logros = db.relationship('LogroUsuario', backref='usuario', lazy='dynamic')
    sesiones = db.relationship('SesionPractica', backref='usuario', lazy='dynamic')
    
    @property
    def porcentaje_aciertos(self):
        if self.ejercicios_totales == 0:
            return 0
        return (self.ejercicios_acertados / self.ejercicios_totales) * 100
    
    @property
    def progreso_nivel(self):
        # Experiencia necesaria para siguiente nivel: 100 puntos
        exp_siguiente = self.nivel * 100
        return (self.experiencia / exp_siguiente) * 100 if exp_siguiente > 0 else 0
    
    @property
    def ejercicios_pendientes(self):
        completados = ProgresoEjercicio.query.filter_by(usuario_id=self.id, completado=True).count()
        return 100 - completados
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def calcular_nivel(self):
        # Cada nivel requiere 100 puntos de experiencia
        self.nivel = (self.experiencia // 100) + 1
        return self.nivel
    
    def actualizar_racha(self):
        hoy = datetime.now().date()
        if self.ultima_practica:
            ultima = self.ultima_practica.date()
            if (hoy - ultima).days == 1:
                self.racha_actual += 1
                if self.racha_actual > self.mejor_racha:
                    self.mejor_racha = self.racha_actual
            elif (hoy - ultima).days > 1:
                self.racha_actual = 1
        else:
            self.racha_actual = 1
        self.ultima_practica = datetime.now()

class Ejercicio(db.Model):
    __tablename__ = 'ejercicios'
    
    id = db.Column(db.Integer, primary_key=True)
    ejercicio_id = db.Column(db.Integer, unique=True)
    oracion = db.Column(db.Text, nullable=False)
    cd_correcto = db.Column(db.String(200), nullable=False)
    opciones_incorrectas = db.Column(db.Text)
    explicacion = db.Column(db.Text)
    dificultad = db.Column(db.Integer, default=1)
    categoria = db.Column(db.String(50))
    pista = db.Column(db.Text)
    
    # Estadísticas globales del ejercicio
    veces_usado = db.Column(db.Integer, default=0)
    veces_acertado = db.Column(db.Integer, default=0)
    
    @property
    def opciones(self):
        return json.loads(self.opciones_incorrectas) if self.opciones_incorrectas else []
    
    @opciones.setter
    def opciones(self, value):
        self.opciones_incorrectas = json.dumps(value)
    
    @property
    def porcentaje_acierto_global(self):
        if self.veces_usado == 0:
            return 0
        return (self.veces_acertado / self.veces_usado) * 100

class ProgresoEjercicio(db.Model):
    __tablename__ = 'progreso_ejercicios'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    ejercicio_id = db.Column(db.Integer, db.ForeignKey('ejercicios.id'))
    completado = db.Column(db.Boolean, default=False)
    acertado = db.Column(db.Boolean)
    tiempo_respuesta = db.Column(db.Float)
    intentos = db.Column(db.Integer, default=0)
    fecha_ultimo_intento = db.Column(db.DateTime, default=datetime.utcnow)
    mejor_tiempo = db.Column(db.Float)
    
    ejercicio = db.relationship('Ejercicio')
    
    @property
    def necesita_repaso(self):
        # Si no se ha practicado en más de 7 días
        if self.completado and self.fecha_ultimo_intento:
            dias = (datetime.now() - self.fecha_ultimo_intento).days
            return dias > 7
        return False

class Logro(db.Model):
    __tablename__ = 'logros'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text)
    icono = db.Column(db.String(50))
    puntos_requeridos = db.Column(db.Integer)
    ejercicios_requeridos = db.Column(db.Integer)
    racha_requerida = db.Column(db.Integer)
    medalla = db.Column(db.String(20))  # bronce, plata, oro, platino
    categoria = db.Column(db.String(50))  # ejercicios, racha, velocidad, etc.
    
    def __repr__(self):
        return f'<Logro {self.nombre}>'

class LogroUsuario(db.Model):
    __tablename__ = 'logros_usuario'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    logro_id = db.Column(db.Integer, db.ForeignKey('logros.id'))
    fecha_obtenido = db.Column(db.DateTime, default=datetime.utcnow)
    
    logro = db.relationship('Logro')

class SesionPractica(db.Model):
    __tablename__ = 'sesiones_practica'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    modo = db.Column(db.String(50))
    ejercicios_completados = db.Column(db.Integer)
    aciertos = db.Column(db.Integer)
    puntos_obtenidos = db.Column(db.Integer)
    estrellas_obtenidas = db.Column(db.Integer)
    tiempo_total = db.Column(db.Float)
    
    @property
    def porcentaje_aciertos(self):
        if self.ejercicios_completados == 0:
            return 0
        return (self.aciertos / self.ejercicios_completados) * 100

@login_manager.user_loader
def load_user(id):
    return User.query.get(int(id))
