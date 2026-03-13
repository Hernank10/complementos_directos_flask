from app import create_app, db
from app.models import Ejercicio, Logro
import json
import os

app = create_app()

with app.app_context():
    # Crear el directorio instance si no existe
    instance_dir = os.path.join(os.path.dirname(__file__), 'instance')
    os.makedirs(instance_dir, exist_ok=True)
    print(f"✅ Directorio instance verificado: {instance_dir}")
    
    # Crear todas las tablas
    db.create_all()
    print("✅ Tablas creadas")
    
    # Cargar ejercicios del JSON
    json_path = os.path.join(os.path.dirname(__file__), 'app', 'data', 'ejercicios.json')
    
    # Verificar que el archivo JSON existe
    if not os.path.exists(json_path):
        print(f"❌ Archivo JSON no encontrado: {json_path}")
        # Crear un archivo JSON básico si no existe
        os.makedirs(os.path.dirname(json_path), exist_ok=True)
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump({"ejercicios": []}, f)
        print("✅ Archivo JSON creado")
    
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        ejercicios_data = data['ejercicios']
    
    print(f"📊 Ejercicios encontrados en JSON: {len(ejercicios_data)}")
    
    # Insertar ejercicios
    for ej in ejercicios_data:
        ejercicio = Ejercicio.query.filter_by(ejercicio_id=ej['id']).first()
        if not ejercicio:
            ejercicio = Ejercicio(
                ejercicio_id=ej['id'],
                oracion=ej['oracion'],
                cd_correcto=ej['cd_correcto'],
                opciones=ej['opciones_incorrectas'],
                explicacion=ej['explicacion'],
                dificultad=ej['dificultad'],
                categoria=ej['categoria'],
                pista=ej['pista']
            )
            db.session.add(ejercicio)
    
    # Crear logros
    logros = [
        Logro(nombre='Principiante', descripcion='Completa tus primeros 10 ejercicios', 
              icono='bi-star', ejercicios_requeridos=10, medalla='bronce'),
        Logro(nombre='Aprendiz', descripcion='Completa 25 ejercicios', 
              icono='bi-star-fill', ejercicios_requeridos=25, medalla='bronce'),
        Logro(nombre='Experto', descripcion='Completa 50 ejercicios', 
              icono='bi-trophy', ejercicios_requeridos=50, medalla='plata'),
        Logro(nombre='Maestro', descripcion='Completa los 100 ejercicios', 
              icono='bi-trophy-fill', ejercicios_requeridos=100, medalla='oro'),
        Logro(nombre='Racha de 7 días', descripcion='Practica 7 días seguidos', 
              icono='bi-calendar-check', racha_requerida=7, medalla='bronce'),
        Logro(nombre='Racha de 30 días', descripcion='Practica 30 días seguidos', 
              icono='bi-calendar-check-fill', racha_requerida=30, medalla='oro'),
        Logro(nombre='Perfecto', descripcion='Completa 10 ejercicios seguidos sin fallos', 
              icono='bi-emoji-heart-eyes', ejercicios_requeridos=10, medalla='plata'),
        Logro(nombre='Velocista', descripcion='Responde 5 ejercicios en menos de 3 segundos cada uno', 
              icono='bi-lightning', ejercicios_requeridos=5, medalla='bronce'),
    ]
    
    for logro in logros:
        if not Logro.query.filter_by(nombre=logro.nombre).first():
            db.session.add(logro)
    
    db.session.commit()
    
    # Verificar que se creó la base de datos
    db_path = os.path.join(instance_dir, 'app.db')
    if os.path.exists(db_path):
        print(f"✅ Base de datos creada en: {db_path}")
        print(f"📊 Tamaño: {os.path.getsize(db_path)} bytes")
    else:
        print(f"❌ No se pudo crear la base de datos en: {db_path}")
    
    print(f"📊 Total ejercicios: {Ejercicio.query.count()}")
    print(f"🏆 Total logros: {Logro.query.count()}")
