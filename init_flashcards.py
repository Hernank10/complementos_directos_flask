#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script de inicialización de flashcards de estudio
Carga las 50 flashcards desde el archivo JSON a la base de datos
"""

from app import create_app, db
from app.models_flashcard import FlashcardEstudio
import json
import os
import sys

def inicializar_flashcards():
    """Función principal para inicializar las flashcards"""
    
    print("=" * 60)
    print("INICIALIZACIÓN DE FLASHCARDS DE ESTUDIO")
    print("=" * 60)
    
    # Crear aplicación y contexto
    app = create_app()
    
    with app.app_context():
        # Verificar que las tablas existen
        try:
            # Crear tablas si no existen
            db.create_all()
            print("✅ Tablas verificadas/creadas correctamente")
        except Exception as e:
            print(f"❌ Error al crear tablas: {e}")
            return False
        
        # Ruta al archivo JSON
        json_path = os.path.join(os.path.dirname(__file__), 'app', 'data', 'flashcards_estudio.json')
        
        # Verificar que el archivo JSON existe
        if not os.path.exists(json_path):
            print(f"❌ ERROR: Archivo no encontrado: {json_path}")
            print("\nPor favor, asegúrate de que el archivo existe en:")
            print(f"   {json_path}")
            print("\nPuedes crearlo con el comando:")
            print("   nano app/data/flashcards_estudio.json")
            return False
        
        print(f"📁 Archivo JSON encontrado: {json_path}")
        
        # Cargar datos del JSON
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                flashcards_data = data.get('flashcards', [])
        except json.JSONDecodeError as e:
            print(f"❌ Error al decodificar JSON: {e}")
            return False
        except Exception as e:
            print(f"❌ Error al leer archivo: {e}")
            return False
        
        total_json = len(flashcards_data)
        print(f"📊 Flashcards encontradas en JSON: {total_json}")
        
        if total_json == 0:
            print("❌ El archivo JSON no contiene flashcards")
            return False
        
        # Contadores para estadísticas
        nuevas = 0
        actualizadas = 0
        existentes = 0
        
        # Insertar o actualizar flashcards
        for fc in flashcards_data:
            # Validar que la flashcard tenga los campos necesarios
            if not all(k in fc for k in ['id', 'titulo', 'contenido']):
                print(f"⚠️ Flashcard con ID {fc.get('id', 'desconocido')} tiene campos incompletos")
                continue
            
            # Buscar si ya existe
            existente = FlashcardEstudio.query.filter_by(flashcard_id=fc['id']).first()
            
            if existente:
                # Actualizar flashcard existente
                existente.titulo = fc['titulo']
                existente.contenido = fc['contenido']
                existente.ejemplo = fc.get('ejemplo', '')
                existente.categoria = fc.get('categoria', 'General')
                existente.nivel = fc.get('nivel', 1)
                existente.imagen = fc.get('imagen')
                actualizadas += 1
            else:
                # Crear nueva flashcard
                nueva = FlashcardEstudio(
                    flashcard_id=fc['id'],
                    titulo=fc['titulo'],
                    contenido=fc['contenido'],
                    ejemplo=fc.get('ejemplo', ''),
                    categoria=fc.get('categoria', 'General'),
                    nivel=fc.get('nivel', 1),
                    imagen=fc.get('imagen')
                )
                db.session.add(nueva)
                nuevas += 1
            
            existentes += 1
        
        # Guardar cambios
        try:
            db.session.commit()
            print(f"✅ Cambios guardados en la base de datos")
        except Exception as e:
            print(f"❌ Error al guardar en BD: {e}")
            db.session.rollback()
            return False
        
        # Mostrar estadísticas finales
        print("\n" + "=" * 60)
        print("ESTADÍSTICAS DE INICIALIZACIÓN")
        print("=" * 60)
        print(f"📊 Total en JSON:          {total_json}")
        print(f"✅ Flashcards nuevas:       {nuevas}")
        print(f"🔄 Flashcards actualizadas: {actualizadas}")
        print(f"📚 Total en base de datos:  {FlashcardEstudio.query.count()}")
        
        # Mostrar distribución por categoría
        print("\n" + "=" * 60)
        print("DISTRIBUCIÓN POR CATEGORÍA")
        print("=" * 60)
        
        categorias = db.session.query(
            FlashcardEstudio.categoria, 
            db.func.count(FlashcardEstudio.id)
        ).group_by(FlashcardEstudio.categoria).all()
        
        for cat, count in categorias:
            print(f"📌 {cat}: {count} flashcards")
        
        # Mostrar distribución por nivel
        print("\n" + "=" * 60)
        print("DISTRIBUCIÓN POR NIVEL")
        print("=" * 60)
        
        niveles = db.session.query(
            FlashcardEstudio.nivel, 
            db.func.count(FlashcardEstudio.id)
        ).group_by(FlashcardEstudio.nivel).all()
        
        for nivel, count in niveles:
            print(f"🎯 Nivel {nivel}: {count} flashcards")
        
        print("\n" + "=" * 60)
        print("✅ INICIALIZACIÓN COMPLETADA EXITOSAMENTE")
        print("=" * 60)
        
        return True

def verificar_instalacion():
    """Verifica que todo esté correctamente instalado"""
    print("\n" + "=" * 60)
    print("VERIFICACIÓN DE INSTALACIÓN")
    print("=" * 60)
    
    app = create_app()
    with app.app_context():
        # Verificar modelo
        try:
            from app.models_flashcard import FlashcardEstudio
            print("✅ Modelo FlashcardEstudio importado correctamente")
        except ImportError as e:
            print(f"❌ Error al importar modelo: {e}")
            return False
        
        # Verificar tabla
        try:
            count = FlashcardEstudio.query.count()
            print(f"✅ Tabla flashcards_estudio accesible ({count} registros)")
        except Exception as e:
            print(f"❌ Error al acceder a la tabla: {e}")
            return False
        
        # Verificar blueprint
        try:
            from app.routes_flashcard import flashcard_bp
            print("✅ Blueprint de flashcards importado correctamente")
        except ImportError as e:
            print(f"❌ Error al importar blueprint: {e}")
            return False
    
    print("✅ Verificación completada")
    return True

if __name__ == "__main__":
    print("\n🚀 Iniciando proceso de inicialización de flashcards...\n")
    
    # Ejecutar inicialización
    if inicializar_flashcards():
        print("\n🔍 Verificando instalación...")
        verificar_instalacion()
        
        print("\n📝 Próximos pasos:")
        print("   1. Ejecuta 'flask run' para iniciar la aplicación")
        print("   2. Accede a http://127.0.0.1:5000/flashcard/")
        print("   3. ¡Comienza a estudiar!")
    else:
        print("\n❌ La inicialización falló. Revisa los errores arriba.")
        sys.exit(1)
