from app import create_app, db
from app.models import User, Ejercicio, ProgresoEjercicio, Logro, LogroUsuario, SesionPractica

app = create_app()

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Ejercicio': Ejercicio,
        'ProgresoEjercicio': ProgresoEjercicio,
        'Logro': Logro,
        'LogroUsuario': LogroUsuario,
        'SesionPractica': SesionPractica
    }

if __name__ == '__main__':
    app.run(debug=True)
