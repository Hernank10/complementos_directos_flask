from flask import Blueprint, render_template, redirect, url_for, flash, request, session, jsonify
from flask_login import login_required, current_user
from app import db
from app.models_flashcard import FlashcardEstudio, ProgresoFlashcard, ColeccionFlashcard
from datetime import datetime
import json
import random

flashcard_bp = Blueprint('flashcard', __name__, url_prefix='/flashcard')

@flashcard_bp.route('/')
@login_required
def index():
    """Página principal de flashcards"""
    total_flashcards = FlashcardEstudio.query.count()
    progreso = ProgresoFlashcard.query.filter_by(usuario_id=current_user.id).all()
    
    vistas = len([p for p in progreso if p.visto])
    dominadas = len([p for p in progreso if p.dominado])
    pendientes = total_flashcards - vistas
    necesidad_revision = len([p for p in progreso if p.necesita_revision])
    
    # Flashcards por categoría
    categorias = {}
    for fc in FlashcardEstudio.query.all():
        if fc.categoria not in categorias:
            categorias[fc.categoria] = {'total': 0, 'vistas': 0, 'dominadas': 0}
        categorias[fc.categoria]['total'] += 1
    
    for p in progreso:
        fc = FlashcardEstudio.query.get(p.flashcard_id)
        if fc and fc.categoria in categorias:
            if p.visto:
                categorias[fc.categoria]['vistas'] += 1
            if p.dominado:
                categorias[fc.categoria]['dominadas'] += 1
    
    return render_template('flashcard/index.html',
                         total=total_flashcards,
                         vistas=vistas,
                         dominadas=dominadas,
                         pendientes=pendientes,
                         necesidad_revision=necesidad_revision,
                         categorias=categorias)

@flashcard_bp.route('/estudiar')
@login_required
def estudiar():
    """Iniciar sesión de estudio de flashcards"""
    modo = request.args.get('modo', 'nuevas')  # nuevas, revision, todas
    
    progreso = ProgresoFlashcard.query.filter_by(usuario_id=current_user.id).all()
    vistas_ids = [p.flashcard_id for p in progreso if p.visto]
    dominadas_ids = [p.flashcard_id for p in progreso if p.dominado]
    
    if modo == 'nuevas':
        # Flashcards no vistas
        disponibles = FlashcardEstudio.query.filter(~FlashcardEstudio.id.in_(vistas_ids)).all()
    elif modo == 'revision':
        # Flashcards que necesitan revisión
        necesita_ids = [p.flashcard_id for p in progreso if p.necesita_revision]
        disponibles = FlashcardEstudio.query.filter(FlashcardEstudio.id.in_(necesita_ids)).all()
    else:
        # Todas las flashcards
        disponibles = FlashcardEstudio.query.all()
    
    if not disponibles:
        flash('¡No hay flashcards disponibles en este modo!', 'info')
        return redirect(url_for('flashcard.index'))
    
    # Seleccionar 10 flashcards aleatorias
    seleccion = random.sample(disponibles, min(10, len(disponibles)))
    
    session['estudio'] = {
        'flashcards': [f.id for f in seleccion],
        'actual': 0,
        'modo': modo,
        'inicio': datetime.now().isoformat()
    }
    
    return redirect(url_for('flashcard.mostrar', num=0))

@flashcard_bp.route('/mostrar/<int:num>', methods=['GET', 'POST'])
@login_required
def mostrar(num):
    """Mostrar flashcard actual"""
    estudio = session.get('estudio')
    if not estudio or num >= len(estudio['flashcards']):
        return redirect(url_for('flashcard.resultados'))
    
    flashcard = FlashcardEstudio.query.get(estudio['flashcards'][num])
    
    if request.method == 'POST':
        # Marcar como visto/dominado
        accion = request.form.get('accion')
        
        progreso = ProgresoFlashcard.query.filter_by(
            usuario_id=current_user.id,
            flashcard_id=flashcard.id
        ).first()
        
        if not progreso:
            progreso = ProgresoFlashcard(
                usuario_id=current_user.id,
                flashcard_id=flashcard.id
            )
            db.session.add(progreso)
        
        progreso.visto = True
        progreso.ultima_revision = datetime.now()
        progreso.veces_revisado += 1
        
        if accion == 'dominar':
            progreso.dominado = True
        elif accion == 'repasar':
            progreso.dominado = False
        
        flashcard.veces_visto += 1
        db.session.commit()
        
        # Siguiente flashcard
        estudio['actual'] = num + 1
        session['estudio'] = estudio
        
        if num < len(estudio['flashcards']) - 1:
            return redirect(url_for('flashcard.mostrar', num=num + 1))
        else:
            return redirect(url_for('flashcard.resultados'))
    
    return render_template('flashcard/mostrar.html',
                         flashcard=flashcard,
                         num=num,
                         total=len(estudio['flashcards']))

@flashcard_bp.route('/resultados')
@login_required
def resultados():
    """Mostrar resultados de la sesión de estudio"""
    estudio = session.get('estudio', {})
    session.pop('estudio', None)
    
    return render_template('flashcard/resultados.html',
                         total=len(estudio.get('flashcards', [])),
                         modo=estudio.get('modo', ''))

@flashcard_bp.route('/colecciones')
@login_required
def colecciones():
    """Ver colecciones de flashcards"""
    colecciones = ColeccionFlashcard.query.filter_by(usuario_id=current_user.id).all()
    return render_template('flashcard/colecciones.html', colecciones=colecciones)

@flashcard_bp.route('/coleccion/nueva', methods=['GET', 'POST'])
@login_required
def nueva_coleccion():
    """Crear nueva colección de flashcards"""
    if request.method == 'POST':
        nombre = request.form.get('nombre')
        descripcion = request.form.get('descripcion')
        flashcards = request.form.getlist('flashcards')
        
        coleccion = ColeccionFlashcard(
            usuario_id=current_user.id,
            nombre=nombre,
            descripcion=descripcion,
            lista_flashcards=[int(f) for f in flashcards]
        )
        
        db.session.add(coleccion)
        db.session.commit()
        
        flash('Colección creada exitosamente', 'success')
        return redirect(url_for('flashcard.colecciones'))
    
    todas = FlashcardEstudio.query.all()
    return render_template('flashcard/nueva_coleccion.html', flashcards=todas)

@flashcard_bp.route('/api/progreso')
@login_required
def api_progreso():
    """API para obtener progreso en flashcards"""
    progreso = ProgresoFlashcard.query.filter_by(usuario_id=current_user.id).all()
    total = FlashcardEstudio.query.count()
    
    data = {
        'total': total,
        'vistas': len([p for p in progreso if p.visto]),
        'dominadas': len([p for p in progreso if p.dominado]),
        'necesitan_revision': len([p for p in progreso if p.necesita_revision])
    }
    
    return jsonify(data)

@flashcard_bp.route('/api/estadisticas')
@login_required
def api_estadisticas():
    """API para estadísticas detalladas"""
    progreso = ProgresoFlashcard.query.filter_by(usuario_id=current_user.id).all()
    
    # Progreso por nivel
    niveles = {1: {'total': 0, 'vistas': 0}, 
               2: {'total': 0, 'vistas': 0}, 
               3: {'total': 0, 'vistas': 0}}
    
    for fc in FlashcardEstudio.query.all():
        niveles[fc.nivel]['total'] += 1
    
    for p in progreso:
        fc = FlashcardEstudio.query.get(p.flashcard_id)
        if fc:
            niveles[fc.nivel]['vistas'] += 1
    
    return jsonify(niveles)
