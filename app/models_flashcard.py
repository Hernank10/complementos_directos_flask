from datetime import datetime
import json
from app.extensions import db  # Importar db desde extensions, no desde app

class FlashcardEstudio(db.Model):
    __tablename__ = 'flashcards_estudio'
    
    id = db.Column(db.Integer, primary_key=True)
    flashcard_id = db.Column(db.Integer, unique=True)
    titulo = db.Column(db.String(200), nullable=False)
    contenido = db.Column(db.Text, nullable=False)
    ejemplo = db.Column(db.Text)
    categoria = db.Column(db.String(100))
    nivel = db.Column(db.Integer, default=1)
    imagen = db.Column(db.String(500))
    veces_visto = db.Column(db.Integer, default=0)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Flashcard {self.titulo}>'

class ProgresoFlashcard(db.Model):
    __tablename__ = 'progreso_flashcard'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    flashcard_id = db.Column(db.Integer, db.ForeignKey('flashcards_estudio.id'))
    visto = db.Column(db.Boolean, default=False)
    dominado = db.Column(db.Boolean, default=False)
    ultima_revision = db.Column(db.DateTime, default=datetime.utcnow)
    veces_revisado = db.Column(db.Integer, default=0)
    nota_personal = db.Column(db.Text)
    
    # Relaciones
    usuario = db.relationship('User', backref='flashcards_progreso')
    flashcard = db.relationship('FlashcardEstudio', backref='progreso_usuarios')
    
    @property
    def necesita_revision(self):
        if self.dominado:
            return False
        if self.ultima_revision:
            dias = (datetime.now() - self.ultima_revision).days
            return dias > 7
        return True

class ColeccionFlashcard(db.Model):
    __tablename__ = 'colecciones_flashcard'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    nombre = db.Column(db.String(100))
    descripcion = db.Column(db.Text)
    flashcards = db.Column(db.Text)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relación
    usuario = db.relationship('User', backref='colecciones_flashcard')
    
    @property
    def lista_flashcards(self):
        return json.loads(self.flashcards) if self.flashcards else []
    
    @lista_flashcards.setter
    def lista_flashcards(self, value):
        self.flashcards = json.dumps(value)
