import os
from flask import Flask, flash, jsonify, render_template, request, redirect, url_for, make_response
from conexion import db
from modelos import Usuario, Carrera
from datetime import date, datetime
from sqlalchemy import or_
import io
import pandas as pd
import pdfkit

app = Flask(__name__)
app.secret_key = 'TU_SECRET_KEY'  # clave secreta para sesiones

# ===============================
# CONFIGURACIÓN BASE DE DATOS
# ===============================
app.config['SQLALCHEMY_DATABASE_URI'] = (
    "mssql+pyodbc://JAIRO\\SQLEXPRESS/BibliotecaUNAH"
    "?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ===============================
# INICIALIZAR BASE DE DATOS
# ===============================
db.init_app(app)

# MODELO PARA LAS NOTIFICACIONES (Mapeado a tu SQLAlchemy)
class Notificacion(db.Model):
    __tablename__ = 'Notificaciones'
    Id_notificacion = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Mensaje = db.Column(db.String(255), nullable=False)
    Tipo = db.Column(db.String(50), nullable=False)
    Fecha_hora = db.Column(db.DateTime, default=datetime.now)
    Leido = db.Column(db.Boolean, default=False)

with app.app_context():
    db.create_all()

# FUNCIÓN AUXILIAR COMODA PARA GUARDAR ALERTAS
def registrar_notificacion(mensaje, tipo):
    try:
        nueva_notif = Notificacion(Mensaje=mensaje, Tipo=tipo, Fecha_hora=datetime.now(), Leido=False)
        db.session.add(nueva_notif)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Error al guardar notificación: {e}")

# ===============================
# PÁGINA PRINCIPAL
# ===============================
@app.route('/')
def index():
    return render_template('index.html')

# ===============================
# LOGIN
# ===============================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        correo = request.form.get('correo')
        password = request.form.get('password')

        usuario = Usuario.query.filter_by(correo_institucional=correo).first()

        if usuario and usuario.contraseña == password:
            return redirect(url_for('dashboard'))

        flash("Usuario o contraseña incorrectos")
        return redirect(url_for('login'))

    return render_template('login.html')

# ===============================
# DASHBOARD
# ===============================
@app.route('/dashboard')
def dashboard():
    return render_template('panel.html')

# ===============================
# LIBROS
# ===============================
@app.route('/libros')
def libros():
    return render_template('Libros.html')

# ===============================
# PRÉSTAMOS
# ===============================
@app.route('/prestamos')
def prestamos():
    return render_template('gestion-prestamos.html')

# ===============================
# ÁREAS
# ===============================
@app.route('/areas')
def areas():
    return render_template('Area.html')

@app.route('/areas-reservadas')
def areas_reservadas():
    return render_template('areas-reservadas.html')

# ===============================
# MULTAS
# ===============================
@app.route('/multas')
def multas():
    return render_template('Multas.html')

# ===============================
# USUARIOS MOROSOS
# ===============================
@app.route('/usuarios-morosos')
def usuarios_morosos():
    return render_template('usuarios-morosos.html')

# ===============================
# USUARIOS REGISTRADOS
# ===============================
@app.route('/usuarios-registrados')
def usuarios_registrados():
    page = request.args.get('page', 1, type=int)
    per_page = 10 

    query = Usuario.query

    nombre = request.args.get('nombre')
    cuenta = request.args.get('cuenta')
    correo = request.args.get('correo')
    carrera = request.args.get('carrera')
    estado = request.args.get('estado')

    if nombre:
        query = query.filter(
            or_(
                Usuario.primer_nombre.ilike(f"%{nombre}%"),
                Usuario.segundo_nombre.ilike(f"%{nombre}%"),
                Usuario.primer_apellido.ilike(f"%{nombre}%"),
                Usuario.segundo_apellido.ilike(f"%{nombre}%")
            )
        )
    if cuenta:
        query = query.filter(Usuario.numero_cuenta.ilike(f"%{cuenta}%"))
    if correo:
        query = query.filter(Usuario.correo_institucional.ilike(f"%{correo}%"))
    if carrera:
        query = query.filter(Usuario.carrera.has(nombre_carrera=carrera))
    if estado:
        query = query.filter(Usuario.estado == estado)

    usuarios_pag = query.order_by(Usuario.Id_usuario).paginate(page=page, per_page=per_page)
    carreras = Carrera.query.all()

    return render_template(
        'usuarios-registrados.html',
        usuarios=usuarios_pag,
        carreras=carreras,
        nombre=nombre,
        cuenta=cuenta,
        correo=correo,
        carrera=carrera,
        estado=estado
    )

# ===============================
# REGISTRAR USUARIO (CON NOTIFICACIÓN)
# ===============================
@app.route('/registrar_usuario', methods=['POST'])
def registrar_usuario():
    data = request.get_json()
    primer_nombre = data.get("primer_nombre")
    segundo_nombre = data.get("segundo_nombre") or ""
    primer_apellido = data.get("primer_apellido")
    segundo_apellido = data.get("segundo_apellido") or ""
    numero_cuenta = data.get("numero_cuenta")
    correo = data.get("correo")
    carrera = data.get("codigo_carrera")

    try:
        nuevo_usuario = Usuario(
            primer_nombre=primer_nombre,
            segundo_nombre=segundo_nombre,
            primer_apellido=primer_apellido,
            segundo_apellido=segundo_apellido,
            numero_cuenta=numero_cuenta,
            correo_institucional=correo,
            codigo_carrera=carrera,
            fecha_registro=date.today(),
            estado="Activo",
            rol="usuario",
            contraseña="1234"
        )
        db.session.add(nuevo_usuario)
        db.session.commit()

        # DISPARAR NOTIFICACIÓN REAL
        nombre_completo = f"{primer_nombre} {primer_apellido}".strip()
        registrar_notificacion(f"Se registró al usuario <strong>{nombre_completo}</strong>.", "registro")

        usuario_dict = {
            "id": nuevo_usuario.Id_usuario,
            "primer_nombre": nuevo_usuario.primer_nombre,
            "segundo_nombre": nuevo_usuario.segundo_nombre,
            "primer_apellido": nuevo_usuario.primer_apellido,
            "segundo_apellido": nuevo_usuario.segundo_apellido,
            "numero_cuenta": nuevo_usuario.numero_cuenta,
            "correo_institucional": nuevo_usuario.correo_institucional,
            "codigo_carrera": nuevo_usuario.codigo_carrera,
            "nombre_carrera": nuevo_usuario.carrera.nombre_carrera,
            "fecha_registro": nuevo_usuario.fecha_registro.strftime("%d/%m/%Y"),
            "estado": nuevo_usuario.estado,
            "rol": nuevo_usuario.rol
        }

        return jsonify(success=True, usuario=usuario_dict)

    except Exception as e:
        db.session.rollback()
        return jsonify(success=False, error=str(e))

# ===============================
# OBTENER UN USUARIO
# ===============================
@app.route('/usuario/<int:usuario_id>')
def obtener_usuario(usuario_id):
    usuario = Usuario.query.get_or_404(usuario_id)
    return jsonify({
        "Id_usuario": usuario.Id_usuario,
        "primer_nombre": usuario.primer_nombre,
        "segundo_nombre": usuario.segundo_nombre,
        "primer_apellido": usuario.primer_apellido,
        "segundo_apellido": usuario.segundo_apellido,
        "numero_cuenta": usuario.numero_cuenta,
        "correo_institucional": usuario.correo_institucional,
        "codigo_carrera": usuario.codigo_carrera
    })

# ===============================
# CAMBIAR ESTADO (CON NOTIFICACIÓN)
# ===============================
@app.route('/usuario/<int:usuario_id>/cambiar_estado', methods=['POST'])
def cambiar_estado(usuario_id):
    try:
        usuario = Usuario.query.get_or_404(usuario_id)
        usuario.estado = "Inactivo" if usuario.estado == "Activo" else "Activo"
        
        # DISPARAR NOTIFICACIÓN REAL
        nombre_lbl = f"{usuario.primer_nombre or ''} {usuario.primer_apellido or ''}".strip()
        registrar_notificacion(f"Estado cambiado a <strong>{usuario.estado}</strong> para {nombre_lbl}.", "estado")
        
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)})

# ===============================
# ACTUALIZAR USUARIO (CON NOTIFICACIÓN)
# ===============================
@app.route('/actualizar_usuario/<int:id_usuario>', methods=['POST'])
def actualizar_usuario(id_usuario):
    data = request.get_json()
    usuario = Usuario.query.get_or_404(id_usuario)

    existe = Usuario.query.filter(
        Usuario.numero_cuenta == data.get("numero_cuenta"),
        Usuario.Id_usuario != id_usuario
    ).first()

    if existe:
        return jsonify(success=False, error="El número de cuenta ya está registrado.")

    primer_nombre = data.get("primer_nombre", "")
    segundo_nombre = data.get("segundo_nombre", "")
    primer_apellido = data.get("primer_apellido", "")
    segundo_apellido = data.get("segundo_apellido", "")

    usuario.primer_nombre = primer_nombre
    usuario.segundo_nombre = segundo_nombre
    usuario.primer_apellido = primer_apellido
    usuario.segundo_apellido = segundo_apellido

    usuario.numero_cuenta = data.get("numero_cuenta")
    usuario.correo_institucional = data.get("correo")
    usuario.codigo_carrera = data.get("codigo_carrera")

    try:
        db.session.commit()

        # DISPARAR NOTIFICACIÓN REAL
        nombre_editado = f"{primer_nombre} {primer_apellido}".strip()
        registrar_notificacion(f"Se actualizó el usuario <strong>{nombre_editado}</strong>.", "edicion")

        return jsonify(success=True, usuario={
            "id": usuario.Id_usuario,
            "primer_nombre": usuario.primer_nombre,
            "segundo_nombre": usuario.segundo_nombre,
            "primer_apellido": usuario.primer_apellido,
            "segundo_apellido": usuario.segundo_apellido,
            "numero_cuenta": usuario.numero_cuenta,
            "correo_institucional": usuario.correo_institucional,
            "codigo_carrera": usuario.codigo_carrera,
            "nombre_carrera": usuario.carrera.nombre_carrera,
            "fecha_registro": usuario.fecha_registro.strftime("%d/%m/%Y"),
            "estado": usuario.estado
        })

    except Exception as e:
        db.session.rollback()
        return jsonify(success=False, error=str(e))

# ==========================================
# EXPORTACIONES (EXCEL, PDF, WORD)
# ==========================================
@app.route('/usuarios/exportar/excel')
def exportar_excel():
    nombre = request.args.get('nombre')
    cuenta = request.args.get('cuenta')
    correo = request.args.get('correo')
    carrera = request.args.get('carrera')
    estado = request.args.get('estado')

    query = Usuario.query
    if nombre:
        query = query.filter(or_(Usuario.primer_nombre.ilike(f"%{nombre}%"), Usuario.primer_apellido.ilike(f"%{nombre}%")))
    if cuenta:
        query = query.filter(Usuario.numero_cuenta.ilike(f"%{cuenta}%"))
    if correo:
        query = query.filter(Usuario.correo_institucional.ilike(f"%{correo}%"))
    if carrera:
        query = query.filter(Usuario.carrera.has(nombre_carrera=carrera))
    if estado:
        query = query.filter(Usuario.estado == estado)

    usuarios = query.order_by(Usuario.Id_usuario).all()

    data = []
    for u in usuarios:
        data.append({
            "Nombre Completo": f"{u.primer_nombre or ''} {u.segundo_nombre or ''} {u.primer_apellido or ''} {u.segundo_apellido or ''}".strip(),
            "N° de Cuenta": u.numero_cuenta,
            "Correo Institucional": u.correo_institucional,
            "Carrera": u.carrera.nombre_carrera if u.carrera else "",
            "Fecha de Registro": u.fecha_registro.strftime("%d/%m/%Y") if u.fecha_registro else "",
            "Estado": u.estado
        })

    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Usuarios Registrados')
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = 'attachment; filename=Reporte_Usuarios.xlsx'
    response.headers['Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    return response

@app.route('/usuarios/exportar/pdf')
def exportar_usuarios_pdf():
    nombre = request.args.get('nombre', '')
    cuenta = request.args.get('cuenta', '')
    correo = request.args.get('correo', '')
    carrera = request.args.get('carrera', '')
    estado = request.args.get('estado', '')

    query = Usuario.query
    if nombre:
        query = query.filter(Usuario.primer_nombre.like(f"%{nombre}%") | Usuario.primer_apellido.like(f"%{nombre}%"))
    if cuenta:
        query = query.filter(Usuario.numero_cuenta.like(f"%{cuenta}%"))
    if correo:
        query = query.filter(Usuario.correo_institucional.like(f"%{correo}%"))
    if carrera:
        query = query.join(Usuario.carrera).filter(Carrera.nombre_carrera == carrera)
    if estado:
        query = query.filter(Usuario.estado == estado)

    usuarios_filtrados = query.all()
    total = len(usuarios_filtrados)
    activos = len([u for u in usuarios_filtrados if u.estado == 'Activo'])
    inactivos = len([u for u in usuarios_filtrados if u.estado == 'Inactivo'])

    ruta_logo_sb = 'http://127.0.0.1:5000/static/img/logoss_sb.png'   
    ruta_logo_unah = 'http://127.0.0.1:5000/static/img/logos_unah.png'

    html_renderizado = render_template(
        'reporte_pdf_template.html',
        usuarios=usuarios_filtrados,
        fecha_emision=date.today().strftime('%d/%m/%Y'),
        total_registros=total,
        activos=activos,
        inactivos=inactivos,
        logo_sb=ruta_logo_sb,
        logo_unah=ruta_logo_unah
    )
    
    ruta_wkhtmltopdf = r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe'
    configuracion = pdfkit.configuration(wkhtmltopdf=ruta_wkhtmltopdf)
    
    opciones = {
        'page-size': 'Letter',
        'margin-top': '0.5in',
        'margin-right': '0.5in',
        'margin-bottom': '0.5in',
        'margin-left': '0.5in',
        'encoding': "UTF-8",
        'no-outline': None
    }
    
    pdf_data = pdfkit.from_string(html_renderizado, False, options=opciones, configuration=configuracion)
    response = make_response(pdf_data)
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=Reporte_Usuarios_Registrados.pdf'
    return response

@app.route('/usuarios/exportar/word')
def exportar_word():
    nombre = request.args.get('nombre')
    cuenta = request.args.get('cuenta')
    correo = request.args.get('correo')
    carrera = request.args.get('carrera')
    estado = request.args.get('estado')

    query = Usuario.query
    if nombre:
        query = query.filter(or_(Usuario.primer_nombre.ilike(f"%{nombre}%"), Usuario.primer_apellido.ilike(f"%{nombre}%")))
    if cuenta:
        query = query.filter(Usuario.numero_cuenta.ilike(f"%{cuenta}%"))
    if correo:
        query = query.filter(Usuario.correo_institucional.ilike(f"%{correo}%"))
    if carrera:
        query = query.filter(Usuario.carrera.has(nombre_carrera=carrera))
    if estado:
        query = query.filter(Usuario.estado == estado)

    usuarios = query.order_by(Usuario.Id_usuario).all()
    html_word = render_template('reporte_pdf_template.html', usuarios=usuarios, fecha_emision=date.today().strftime("%d/%m/%Y"), total_registros=len(usuarios), activos=0, inactivos=0)
    
    response = make_response(html_word)
    response.headers['Content-Disposition'] = 'attachment; filename=Reporte_Usuarios.doc'
    response.headers['Content-Type'] = 'application/msword'
    return response

# ===============================
# GESTIÓN DE CONTRASEÑAS
# ===============================
@app.route('/nueva-contrasena/<int:usuario_id>', methods=['GET', 'POST'])
def nueva_contraseña(usuario_id):
    usuario = Usuario.query.get_or_404(usuario_id)
    if request.method == 'POST':
        pwd1 = request.form.get('password1')
        pwd2 = request.form.get('password2')
        if pwd1 != pwd2:
            flash("Las contraseñas no coinciden")
            return redirect(url_for('nueva_contraseña', usuario_id=usuario_id))
        usuario.contraseña = pwd1
        db.session.commit()
        flash("Contraseña actualizada correctamente")
        return redirect(url_for('login'))
    return render_template('nueva_contrasena.html')

@app.route('/recuperar-password', methods=['GET', 'POST'])
def recuperar_password():
    if request.method == 'POST':
        correo = request.form.get('correo')
        usuario = Usuario.query.filter_by(correo_institucional=correo).first()
        if usuario:
            return redirect(url_for('nueva_contraseña', usuario_id=usuario.Id_usuario))
        flash("No existe un usuario con ese correo")
        return redirect(url_for('recuperar_password'))
    return render_template('recuperar.html')

# ==========================================
# ==========================================
# RUTAS PARA EL FRONTEND DE NOTIFICACIONES
# ==========================================
@app.route('/obtener_notificaciones')
def obtener_notificaciones():
    try:
        # Traer las últimas 5 notificaciones usando el nuevo Modelo ORM
        notificaciones = Notificacion.query.order_by(Notificacion.Fecha_hora.desc()).limit(5).all()
        # Contar las no leídas
        conteo = Notificacion.query.filter_by(Leido=False).count()
        
        lista_notificaciones = []
        for n in notificaciones:
            lista_notificaciones.append({
                'id': n.Id_notificacion,
                'mensaje': n.Mensaje,
                'tipo': n.Tipo,
                'fecha_hora': n.Fecha_hora.strftime('%Y-%m-%d %H:%M:%S'),
                'leido': n.Leido
            })
            
        return jsonify({'success': True, 'notificaciones': lista_notificaciones, 'conteo': conteo})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/marcar_leidas', methods=['POST'])
def marcar_leidas():
    try:
        # Marcar todas las filas que estén en falso (False) como verdaderas (True)
        Notificacion.query.filter_by(Leido=False).update({Notificacion.Leido: True})
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

# ===============================
# EJECUTAR APP
# ===============================
if __name__ == '__main__':
    app.run(debug=True)