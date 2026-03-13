#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Script simplificado de inicialización de flashcards
"""

import os
import sys
import json

# Asegurar que podemos importar la app
sys.path.insert(0, os.path.dirname(__file__))

from app import create_app, db
from app.models_flashcard import FlashcardEstudio

def main():
    print("=" * 60)
    print("INICIALIZACIÓN DE FLASHCARDS")
    print("=" * 60)
    
    # Crear aplicación
    app = create_app()
    
    with app.app_context():
        # Crear tablas
        db.create_all()
        print("✅ Tablas creadas/verificadas")
        
        # Cargar JSON
        json_path = os.path.join(os.path.dirname(__file__), 'app', 'data', 'flashcards_estudio.json')
        
        if not os.path.exists(json_path):
            print(f"❌ No se encuentra: {json_path}")
            return
        
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            flashcards = data.get('flashcards', [])
        
        print(f"📊 Cargadas {len(flashcards)} flashcards del JSON")
        
        # Insertar en BD
        count = 0
        for fc in flashcards:
            existe = FlashcardEstudio.query.filter_by(flashcard_id=fc['id']).first()
            if not existe:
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
                count += 1
        
        db.session.commit()
        print(f"✅ {count} nuevas flashcards añadidas")
        print(f"📚 Total en BD: {FlashcardEstudio.query.count()}")
        
        # Mostrar algunas estadísticas
        print("\n📊 Estadísticas:")
        categorias = db.session.query(
            FlashcardEstudio.categoria, 
            db.func.count(FlashcardEstudio.id)
        ).group_by(FlashcardEstudio.categoria).all()
        
        for cat, num in categorias:
            print(f"   {cat}: {num}")

if __name__ == "__main__":
    main()
