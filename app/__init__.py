from flask import Flask
from config import Config
from app.extensions import db, migrate, login_manager, bootstrap

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bootstrap.init_app(app)
    
    login_manager.login_view = 'auth.login'
    
    # Importar modelos (ahora pueden importar db desde extensions)
    from app.models import User, Ejercicio, ProgresoEjercicio, Logro, LogroUsuario, SesionPractica
    
    # Intentar importar modelos de flashcards
    try:
        from app.models_flashcard import FlashcardEstudio, ProgresoFlashcard, ColeccionFlashcard
        print("✅ Modelos de flashcards importados")
    except ImportError as e:
        print(f"⚠️ Modelos de flashcards no disponibles: {e}")
    
    # Registrar blueprints
    from app.routes import main_bp, auth_bp, practicar_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(practicar_bp, url_prefix='/practicar')
    
    try:
        from app.routes_flashcard import flashcard_bp
        app.register_blueprint(flashcard_bp)
        print("✅ Blueprint de flashcards registrado")
    except ImportError as e:
        print(f"⚠️ Blueprint de flashcards no disponible: {e}")
    
    with app.app_context():
        db.create_all()
    
    return app
