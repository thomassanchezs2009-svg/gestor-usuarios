from flask import Flask, render_template, url_for, request, flash, redirect, session, get_flashed_messages
from database import conectar

apps = Flask(__name__)
apps.secret_key = "4648754"


@apps.route('/')
def login():
    return render_template("login.html")


@apps.route('/login', methods=['POST'])
def login_form():
    user_input = request.form["txtusuario"]
    password_input = request.form["txtcontrasena"]

    con = conectar()
    cursor = con.cursor()

    sql = "SELECT * FROM usuario WHERE usuario = %s AND password = %s"
    cursor.execute(sql, (user_input, password_input))
    user = cursor.fetchone()

    cursor.close()
    con.close()

    if user:
        get_flashed_messages()  # 🔥 limpiar mensajes viejos

        session['usuario'] = user[1]
        session['rol'] = user[3]
        session['doc'] = user[4]

        if user[3] == "admin":
            return redirect(url_for("inicio"))
        else:
            return redirect(url_for("inicio_empleado"))
    else:
        flash("Usuario o contraseña incorrecta", "danger")
        return redirect(url_for('login'))


@apps.route('/inicio')
def inicio():
    if session.get('rol') != 'admin':
        return redirect(url_for('inicio_empleado'))

    con = conectar()
    cursor = con.cursor()

    cursor.execute("SELECT * FROM usuario")
    usuarios = cursor.fetchall()

    cursor.execute("SELECT * FROM empleado")
    empleados = cursor.fetchall()

    cursor.close()
    con.close()

    return render_template('index.html', usuarios=usuarios, emple=empleados)


@apps.route('/inicio_empleado')
def inicio_empleado():
    if 'usuario' not in session:
        return redirect(url_for("login"))

    con = conectar()
    cursor = con.cursor()

    cursor.execute("""
        SELECT id, documento, nombre, apellido, cargo, salarioneto, departamento
        FROM empleado
        WHERE documento = %s
    """, (session['doc'],))

    emp = cursor.fetchone()

    cursor.close()
    con.close()

    return render_template('indexempleado.html', emp=emp)


@apps.route('/actualizar_mis_datos', methods=['POST'])
def actualizar_mis_datos():
    if 'usuario' not in session:
        return redirect(url_for('login'))

    id = request.form['id']
    nombre = request.form['nombre']
    apellido = request.form['apellido']
    cargo = request.form['cargo']
    departamento = request.form['departamento']

    con = conectar()
    cursor = con.cursor()

    sql = """
    UPDATE empleado 
    SET nombre=%s, apellido=%s, cargo=%s, departamento=%s
    WHERE id=%s
    """
    cursor.execute(sql, (nombre, apellido, cargo, departamento, id))

    con.commit()
    cursor.close()
    con.close()

    flash("Datos actualizados correctamente", "success")
    return redirect(url_for('inicio_empleado'))


@apps.route("/guardar_usuario", methods=["POST"])
def guardar_usuario():
    if session.get('rol') != 'admin':
        return redirect(url_for('inicio_empleado'))

    usuario = request.form["txtusuario"]
    password = request.form["txtcontrasena"]
    rol = request.form["txtrol"]
    documento = request.form["txtdocumento"]

    con = conectar()
    cursor = con.cursor()

    sql = "INSERT INTO usuario (usuario, password, rol, documento) VALUES (%s, %s, %s, %s)"
    cursor.execute(sql, (usuario, password, rol, documento))

    con.commit()
    cursor.close()
    con.close()

    flash("Usuario registrado", "success")
    return redirect(url_for("inicio"))


@apps.route('/eliminar/<int:id>')
def eliminarusu(id):
    if session.get('rol') != 'admin':
        return redirect(url_for('inicio_empleado'))

    con = conectar()
    cursor = con.cursor()

    cursor.execute("SELECT rol FROM usuario WHERE id_usuario = %s", (id,))
    usuario = cursor.fetchone()

    if usuario and usuario[0] != "admin":
        cursor.execute("DELETE FROM usuario WHERE id_usuario = %s", (id,))
        con.commit()
        flash("Usuario eliminado", "success")
    else:
        flash("No se puede eliminar el administrador", "warning")

    cursor.close()
    con.close()

    return redirect(url_for("inicio"))


@apps.route("/editar_usuario/<int:id>", methods=["GET", "POST"])
def editar_usuario(id):
    if session.get('rol') != 'admin':
        return redirect(url_for('inicio_empleado'))

    con = conectar()
    cursor = con.cursor()

    if request.method == "POST":
        usuario = request.form["txtusuario"]
        password = request.form["txtcontrasena"]
        rol = request.form["txtrol"]
        documento = request.form["txtdocumento"]

        sql = """UPDATE usuario 
                 SET usuario=%s, password=%s, rol=%s, documento=%s 
                 WHERE id_usuario=%s"""
        cursor.execute(sql, (usuario, password, rol, documento, id))
        con.commit()

        cursor.close()
        con.close()

        flash("Usuario actualizado", "success")
        return redirect(url_for("inicio"))

    cursor.execute("SELECT * FROM usuario WHERE id_usuario = %s", (id,))
    usuario = cursor.fetchone()

    cursor.close()
    con.close()

    return render_template("editar_usuario.html", usuario=usuario)


@apps.route("/registrar_empleado", methods=["POST"])
def registrar_empleado():
    if session.get('rol') != 'admin':
        return redirect(url_for('inicio_empleado'))

    documento = request.form["documento"]
    nombre = request.form["nombre"]
    apellido = request.form["apellido"]
    cargo = request.form["cargo"]
    hora_extra = int(request.form["hora_extra"])
    bonificacion = float(request.form["bonificacion"])
    departamento = request.form["departamento"]

    def salario_base(cargo):
        return {
            "gerente": 5000000,
            "administrador": 3500000,
            "contador": 2800000
        }.get(cargo, 1800000)

    base = salario_base(cargo)
    total = base + (hora_extra * 3000) + bonificacion
    salud = total * 0.04
    pension = total * 0.04
    neto = total - salud - pension

    con = conectar()
    cursor = con.cursor()

    sql = """INSERT INTO empleado 
    (documento, nombre, apellido, cargo, salariobru, horas_extra, bonificacion, salud, pension, salarioneto, departamento) 
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""

    cursor.execute(sql, (
        documento, nombre, apellido, cargo,
        total, hora_extra, bonificacion,
        salud, pension, neto, departamento
    ))

    con.commit()
    cursor.close()
    con.close()

    flash("Empleado registrado correctamente", "success")
    return redirect(url_for("inicio"))


@apps.route('/editar_empleado/<int:id>', methods=["GET", "POST"])
def editar_empleado(id):

    if session.get('rol') != 'admin':
        return redirect(url_for('inicio_empleado'))

    con = conectar()
    cursor = con.cursor()

    if request.method == "POST":
        nombre = request.form["nombre"]
        apellido = request.form["apellido"]
        cargo = request.form["cargo"]
        departamento = request.form["departamento"]
        documento = request.form["documento"]

        bonificacion = float(request.form["bonificacion"])
        salarioneto = float(request.form["salarioneto"])

        sql = """UPDATE empleado 
                 SET nombre=%s, apellido=%s, cargo=%s, departamento=%s, 
                     documento=%s, bonificacion=%s, salarioneto=%s
                 WHERE id=%s"""

        cursor.execute(sql, (
            nombre, apellido, cargo, departamento,
            documento, bonificacion, salarioneto, id
        ))

        con.commit()
        cursor.close()
        con.close()

        flash("Empleado actualizado correctamente", "success")
        return redirect(url_for("inicio"))

    cursor.execute("SELECT * FROM empleado WHERE id = %s", (id,))
    empleado = cursor.fetchone()

    cursor.close()
    con.close()

    return render_template("editar_empleado.html", empleado=empleado)


@apps.route('/eliminar_empleado/<int:id>')
def eliminar_empleado(id):
    if session.get('rol') != 'admin':
        return redirect(url_for('inicio_empleado'))

    con = conectar()
    cursor = con.cursor()

    cursor.execute("DELETE FROM empleado WHERE id = %s", (id,))
    con.commit()

    cursor.close()
    con.close()

    flash("Empleado eliminado", "success")
    return redirect(url_for("inicio"))


@apps.route('/salir')
def salir():
    session.clear()
    return redirect(url_for('login'))


if __name__ == "__main__":
    apps.run(debug=True)