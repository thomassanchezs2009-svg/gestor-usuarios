from flask import Flask, render_template, url_for, request, flash, redirect, session
from database import conectar

apps = Flask(__name__)
apps.secret_key = "4648754"

# -------- LOGIN --------
@apps.route('/')
def login():
    return render_template("login.html")


@apps.route('/login', methods=['POST'])
def login_form():
    user_input = request.form["txtusuario"]
    password_input = request.form["txtcontrasena"]

    con = conectar()
    cursor = con.cursor()

    sql = "SELECT * FROM usuarios WHERE usuario = %s AND password = %s"
    cursor.execute(sql, (user_input, password_input))
    user = cursor.fetchone()

    cursor.close()
    con.close()

    if user:
        session['usuario'] = user[1]
        session['rol'] = user[3]
        return redirect(url_for("inicio"))
    else:
        flash("Usuario o contraseña incorrecta", "danger")
        return redirect(url_for('login'))


# -------- INICIO --------
@apps.route('/inicio')
def inicio():
    if 'usuario' not in session:
        return redirect(url_for('login'))

    con = conectar()
    cursor = con.cursor()

    cursor.execute("SELECT * FROM usuarios")
    usuarios = cursor.fetchall()

    cursor.execute("SELECT * FROM empleado")
    empleados = cursor.fetchall()

    cursor.close()
    con.close()

    return render_template('index.html', usuarios=usuarios, emple=empleados)


# -------- SALIR --------
@apps.route('/salir')
def salir():
    session.clear()
    return redirect(url_for('login'))


# -------- ELIMINAR USUARIO --------
@apps.route('/eliminar/<int:id>')
def eliminarusu(id):
    if 'usuario' not in session:
        return redirect(url_for('login'))

    con = conectar()
    cursor = con.cursor()

    cursor.execute("SELECT rol FROM usuarios WHERE id_usuario = %s", (id,))
    usuario = cursor.fetchone()

    if usuario:
        if usuario[0] == "admin":
            flash("No se puede eliminar el administrador", "warning")
        else:
            cursor.execute("DELETE FROM usuarios WHERE id_usuario = %s", (id,))
            con.commit()
            flash("Usuario eliminado", "success")

    cursor.close()
    con.close()

    return redirect(url_for("inicio"))


# -------- GUARDAR USUARIO --------
@apps.route("/guardar_usuario", methods=["POST"])
def guardar_usuario():
    if 'usuario' not in session:
        return redirect(url_for('login'))

    usuario = request.form["txtusuario"]
    password = request.form["txtcontrasena"]
    rol = request.form["txtrol"]
    documento = request.form["txtdocumento"]

    con = conectar()
    cursor = con.cursor()

    sql = "INSERT INTO usuarios (usuario, password, rol, docu_emple) VALUES (%s, %s, %s, %s)"
    cursor.execute(sql, (usuario, password, rol, documento))

    con.commit()
    cursor.close()
    con.close()

    flash("Usuario registrado", "success")
    return redirect(url_for("inicio"))


# -------- REGISTRAR EMPLEADO --------
@apps.route("/registrar_empleado", methods=["POST"])
def registrar_empleado():
    if 'usuario' not in session:
        return redirect(url_for('login'))

    documento = request.form["documento"]
    nombre = request.form["nombre"]
    apellido = request.form["apellido"]
    cargo = request.form["cargo"]
    hora_extra = int(request.form["hora_extra"])
    bonificacion = float(request.form["bonificacion"])
    departamento = request.form["departamento"]

    def salario_base(cargo):
        if cargo == "gerente":
            return 5000000
        elif cargo == "administrador":
            return 3500000
        elif cargo == "contador":
            return 2800000
        else:
            return 1800000

    salariobase = salario_base(cargo)
    salariobru = salariobase + (hora_extra * 3000) + bonificacion
    salud = salariobru * 0.04
    pension = salariobru * 0.04
    salarioneto = salariobru - salud - pension

    con = conectar()
    cursor = con.cursor()

    sql = """INSERT INTO empleado 
    (id_empleado, nom_empleado, ape_empleado, cargo, salario, horas_ex, bonificaciones, salud, pension, salarios_neto, id_dep) 
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)"""

    datos = (
        documento,
        nombre,
        apellido,
        cargo,
        salariobru,
        hora_extra,
        bonificacion,
        salud,
        pension,
        salarioneto,
        departamento
    )

    cursor.execute(sql, datos)
    con.commit()

    cursor.close()
    con.close()

    flash("Empleado registrado correctamente", "success")
    return redirect(url_for("inicio"))


# -------- ELIMINAR EMPLEADO --------
@apps.route('/eliminar_empleado/<int:id>')
def eliminar_empleado(id):
    if 'usuario' not in session:
        return redirect(url_for('login'))

    con = conectar()
    cursor = con.cursor()

    cursor.execute("DELETE FROM empleado WHERE id_empleado = %s", (id,))
    con.commit()

    cursor.close()
    con.close()

    flash("Empleado eliminado", "success")
    return redirect(url_for('inicio'))


if __name__ == "__main__":
    apps.run(debug=True)