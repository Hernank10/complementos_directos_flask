from flask import Blueprint, render_template, redirect, url_for, flash, request, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User, Ejercicio, ProgresoEjercicio, Logro, LogroUsuario, SesionPractica
from app.forms import LoginForm, RegistrationForm
from datetime import datetime, timedelta
import json
import random
import os

# Blueprints
main_bp = Blueprint('main', __name__)
auth_bp = Blueprint('auth', __name__)
practicar_bp = Blueprint('practicar', __name__)

# ============== Rutas Principales ==============
@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/teoria')
def teoria():
    return render_template('teoria.html')

@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Obtener progreso del usuario
    progreso = ProgresoEjercicio.query.filter_by(usuario_id=current_user.id).all()
    ejercicios_completados = len([p for p in progreso if p.completado])
    ejercicios_acertados = len([p for p in progreso if p.acertado])
    
    # Calcular estrellas (3 por cada ejercicio acertado)
    estrellas_totales = ejercicios_acertados * 3
    
    # Obtener logros del usuario
    logros_usuario = LogroUsuario.query.filter_by(usuario_id=current_user.id).all()
    logros_ids = [l.logro_id for l in logros_usuario]
    
    # Obtener sesiones recientes
    sesiones_recientes = SesionPractica.query.filter_by(usuario_id=current_user.id)\
        .order_by(SesionPractica.fecha.desc()).limit(5).all()
    
    # Estadísticas por categoría
    ejercicios_por_categoria = {}
    for ej in Ejercicio.query.all():
        if ej.categoria not in ejercicios_por_categoria:
            ejercicios_por_categoria[ej.categoria] = {'total': 0, 'completados': 0, 'acertados': 0}
        ejercicios_por_categoria[ej.categoria]['total'] += 1
    
    for p in progreso:
        ej = Ejercicio.query.get(p.ejercicio_id)
        if ej and ej.categoria in ejercicios_por_categoria:
            if p.completado:
                ejercicios_por_categoria[ej.categoria]['completados'] += 1
            if p.acertado:
                ejercicios_por_categoria[ej.categoria]['acertados'] += 1
    
    # Ejercicios que necesitan repaso
    necesita_repaso = [p for p in progreso if p.necesita_repaso]
    
    return render_template('dashboard.html',
                         progreso=progreso,
                         ejercicios_completados=ejercicios_completados,
                         ejercicios_acertados=ejercicios_acertados,
                         estrellas_totales=estrellas_totales,
                         logros_usuario=logros_ids,
                         sesiones_recientes=sesiones_recientes,
                         ejercicios_por_categoria=ejercicios_por_categoria,
                         necesita_repaso=len(necesita_repaso))

@main_bp.route('/logros')
@login_required
def logros():
    todos_logros = Logro.query.all()
    logros_usuario = LogroUsuario.query.filter_by(usuario_id=current_user.id).all()
    obtenidos_ids = [l.logro_id for l in logros_usuario]
    
    # Agrupar por categoría
    logros_por_categoria = {}
    for logro in todos_logros:
        if logro.categoria not in logros_por_categoria:
            logros_por_categoria[logro.categoria] = []
        logros_por_categoria[logro.categoria].append(logro)
    
    return render_template('logros/medallas.html',
                         todos_logros=todos_logros,
                         obtenidos_ids=obtenidos_ids,
                         logros_por_categoria=logros_por_categoria)

@main_bp.route('/estadisticas')
@login_required
def estadisticas():
    # Estadísticas semanales
    hoy = datetime.now().date()
    semana = [(hoy - timedelta(days=i)).strftime('%d/%m') for i in range(6, -1, -1)]
    
    progreso_semanal = []
    for i in range(7):
        dia = hoy - timedelta(days=6-i)
        sesiones_dia = SesionPractica.query.filter(
            SesionPractica.usuario_id == current_user.id,
            db.func.date(SesionPractica.fecha) == dia
        ).all()
        ejercicios_dia = sum(s.ejercicios_completados for s in sesiones_dia)
        progreso_semanal.append(ejercicios_dia)
    
    # Estadísticas por dificultad
    stats_dificultad = {1: {'total': 0, 'acertados': 0}, 
                       2: {'total': 0, 'acertados': 0}, 
                       3: {'total': 0, 'acertados': 0}}
    
    for ej in Ejercicio.query.all():
        stats_dificultad[ej.dificultad]['total'] += 1
    
    for p in ProgresoEjercicio.query.filter_by(usuario_id=current_user.id, acertado=True).all():
        ej = Ejercicio.query.get(p.ejercicio_id)
        if ej:
            stats_dificultad[ej.dificultad]['acertados'] += 1
    
    return render_template('estadisticas.html',
                         semana=semana,
                         progreso_semanal=progreso_semanal,
                         stats_dificultad=stats_dificultad)

# ... (resto de las rutas de autenticación igual que antes)

# ============== Práctica ==============
@practicar_bp.route('/')
def index():
    return render_template('practicar/index.html')

@practicar_bp.route('/iniciar')
@login_required
def iniciar():
    ejercicios_completados = [p.ejercicio_id for p in 
                              ProgresoEjercicio.query.filter_by(usuario_id=current_user.id).all()]
    
    # Priorizar ejercicios que necesitan repaso
    necesita_repaso = []
    for p in ProgresoEjercicio.query.filter_by(usuario_id=current_user.id).all():
        if p.necesita_repaso and p.ejercicio_id not in [e.id for e in necesita_repaso]:
            necesita_repaso.append(Ejercicio.query.get(p.ejercicio_id))
    
    # Si hay ejercicios para repaso, incluir algunos
    ejercicios_disponibles = []
    if necesita_repaso:
        ejercicios_disponibles.extend(random.sample(necesita_repaso, min(3, len(necesita_repaso))))
    
    # Completar con ejercicios nuevos
    if len(ejercicios_completados) < 100:
        nuevos = Ejercicio.query.filter(~Ejercicio.id.in_(ejercicios_completados)).all()
        if nuevos:
            ejercicios_disponibles.extend(random.sample(nuevos, min(7, len(nuevos))))
    else:
        # Si ya completó todos, repasar aleatorios
        todos = Ejercicio.query.all()
        ejercicios_disponibles.extend(random.sample(todos, 10))
    
    if not ejercicios_disponibles:
        flash('¡Felicidades! Has completado todos los ejercicios', 'success')
        return redirect(url_for('main.dashboard'))
    
    # Mezclar y limitar a 10
    random.shuffle(ejercicios_disponibles)
    ejercicios_sesion = ejercicios_disponibles[:10]
    
    session['practica'] = {
        'ejercicios': [e.id for e in ejercicios_sesion],
        'actual': 0,
        'aciertos': 0,
        'fallos': 0,
        'inicio': datetime.now().isoformat(),
        'respuestas': []
    }
    
    return redirect(url_for('practicar.flashcard', num=0))

@practicar_bp.route('/flashcard/<int:num>', methods=['GET', 'POST'])
@login_required
def flashcard(num):
    practica = session.get('practica')
    if not practica or num >= len(practica['ejercicios']):
        return redirect(url_for('practicar.resultados'))
    
    ejercicio = Ejercicio.query.get(practica['ejercicios'][num])
    
    if request.method == 'POST':
        respuesta = request.form.get('respuesta', '')
        tiempo = float(request.form.get('tiempo', 0))
        es_correcta = (respuesta == ejercicio.cd_correcto)
        
        practica['respuestas'].append({
            'ejercicio_id': ejercicio.id,
            'respuesta': respuesta,
            'correcta': es_correcta,
            'tiempo': tiempo
        })
        
        if es_correcta:
            practica['aciertos'] += 1
        else:
            practica['fallos'] += 1
        
        session['practica'] = practica
        
        if num < len(practica['ejercicios']) - 1:
            return redirect(url_for('practicar.flashcard', num=num + 1))
        else:
            return redirect(url_for('practicar.resultados'))
    
    opciones = ejercicio.opciones + [ejercicio.cd_correcto]
    random.shuffle(opciones)
    
    return render_template('practicar/flashcard.html',
                         ejercicio=ejercicio,
                         opciones=opciones,
                         num=num,
                         total=len(practica['ejercicios']))

@practicar_bp.route('/resultados')
@login_required
def resultados():
    practica = session.get('practica')
    if not practica:
        return redirect(url_for('practicar.index'))
    
    aciertos = practica['aciertos']
    total = len(practica['ejercicios'])
    porcentaje = (aciertos / total * 100) if total > 0 else 0
    
    # Calcular puntos y experiencia
    puntos_ganados = aciertos * 10
    experiencia_ganada = aciertos * 5
    
    # Calcular estrellas (3 estrellas si 100%, 2 si >70%, 1 si >50%)
    if porcentaje == 100:
        estrellas = 3
    elif porcentaje >= 70:
        estrellas = 2
    elif porcentaje >= 50:
        estrellas = 1
    else:
        estrellas = 0
    
    # Actualizar estadísticas del usuario
    current_user.puntos += puntos_ganados
    current_user.experiencia += experiencia_ganada
    current_user.estrellas += estrellas
    current_user.practicas_completadas += 1
    current_user.ejercicios_acertados += aciertos
    current_user.ejercicios_totales += total
    
    # Actualizar racha
    current_user.actualizar_racha()
    
    # Calcular nivel
    nivel_anterior = current_user.nivel
    current_user.calcular_nivel()
    subio_nivel = current_user.nivel > nivel_anterior
    
    # Calcular medallas basadas en logros
    medallas_ganadas = []
    
    # Actualizar progreso de ejercicios
    tiempo_total = 0
    for respuesta in practica['respuestas']:
        progreso = ProgresoEjercicio.query.filter_by(
            usuario_id=current_user.id,
            ejercicio_id=respuesta['ejercicio_id']
        ).first()
        
        if not progreso:
            progreso = ProgresoEjercicio(
                usuario_id=current_user.id,
                ejercicio_id=respuesta['ejercicio_id']
            )
            db.session.add(progreso)
        
        # Actualizar estadísticas del ejercicio
        ejercicio = Ejercicio.query.get(respuesta['ejercicio_id'])
        ejercicio.veces_usado += 1
        if respuesta['correcta']:
            ejercicio.veces_acertado += 1
        
        progreso.completado = True
        progreso.acertado = respuesta['correcta']
        progreso.tiempo_respuesta = respuesta['tiempo']
        progreso.intentos += 1
        progreso.fecha_ultimo_intento = datetime.now()
        
        if not progreso.mejor_tiempo or respuesta['tiempo'] < progreso.mejor_tiempo:
            progreso.mejor_tiempo = respuesta['tiempo']
        
        tiempo_total += respuesta['tiempo']
    
    current_user.tiempo_total += tiempo_total
    
    # Guardar sesión de práctica
    sesion = SesionPractica(
        usuario_id=current_user.id,
        modo='flashcard',
        ejercicios_completados=total,
        aciertos=aciertos,
        puntos_obtenidos=puntos_ganados,
        estrellas_obtenidas=estrellas,
        tiempo_total=tiempo_total
    )
    db.session.add(sesion)
    
    # Verificar logros
    nuevos_logros = verificar_logros(current_user.id)
    
    db.session.commit()
    
    session.pop('practica', None)
    
    return render_template('practicar/resultados.html',
                         aciertos=aciertos,
                         total=total,
                         porcentaje=porcentaje,
                         puntos=puntos_ganados,
                         experiencia=experiencia_ganada,
                         estrellas=estrellas,
                         subio_nivel=subio_nivel,
                         nivel=current_user.nivel,
                         nuevos_logros=nuevos_logros)

def verificar_logros(usuario_id):
    usuario = User.query.get(usuario_id)
    logros_obtenidos = [l.logro_id for l in LogroUsuario.query.filter_by(usuario_id=usuario_id).all()]
    nuevos_logros = []
    
    # Verificar cada logro
    for logro in Logro.query.all():
        if logro.id in logros_obtenidos:
            continue
        
        cumplido = False
        
        # Logros por cantidad de ejercicios
        if logro.ejercicios_requeridos:
            completados = ProgresoEjercicio.query.filter_by(
                usuario_id=usuario_id, completado=True).count()
            if completados >= logro.ejercicios_requeridos:
                cumplido = True
                # Actualizar contador de medallas
                if logro.medalla == 'bronce':
                    usuario.medallas_bronce += 1
                elif logro.medalla == 'plata':
                    usuario.medallas_plata += 1
                elif logro.medalla == 'oro':
                    usuario.medallas_oro += 1
                elif logro.medalla == 'platino':
                    usuario.medallas_platino += 1
        
        # Logros por racha
        elif logro.racha_requerida:
            if usuario.mejor_racha >= logro.racha_requerida:
                cumplido = True
                if logro.medalla == 'bronce':
                    usuario.medallas_bronce += 1
                elif logro.medalla == 'plata':
                    usuario.medallas_plata += 1
                elif logro.medalla == 'oro':
                    usuario.medallas_oro += 1
                elif logro.medalla == 'platino':
                    usuario.medallas_platino += 1
        
        if cumplido:
            logro_usuario = LogroUsuario(usuario_id=usuario_id, logro_id=logro.id)
            db.session.add(logro_usuario)
            nuevos_logros.append(logro)
    
    return nuevos_logros
