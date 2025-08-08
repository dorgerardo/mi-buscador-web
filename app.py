# app.py

from flask import Flask, render_template, request, redirect, url_for
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import clipboard
import os

# --- Configuración de tu correo electrónico (¡IMPORTANTE!) ---
EMAIL_REMITENTE = "dorcesar1977@gmail.com"
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_SERVER = "smtp.gmail.com"
EMAIL_PORT = 587

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/buscar', methods=['POST'])
def buscar():
    indicativo = request.form['indicativo']

    options = Options()
    # options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    
    driver.maximize_window()

    correo_electronico = "No se pudo encontrar el correo."
    nombre_contacto = "Contacto"
    wait = WebDriverWait(driver, 20)

    try:
        print("Paso 1: Navegando a la página de login de QRZ.com...")
        driver.get("https://www.qrz.com/login")

        print("Paso 2: Esperando a que el campo de usuario esté presente.")
        username_field = wait.until(EC.presence_of_element_located((By.ID, "username")))
        
        print("Paso 3: Campo de usuario encontrado. Ingresando usuario...")
        username_field.send_keys("lu1ncd")
        
        print("Paso 4: Esperando y haciendo clic en el botón 'Next'.")
        next_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Next')]")))
        actions = ActionChains(driver)
        actions.move_to_element(next_button).click().perform()
        
        print("Paso 5: Esperando 2 segundos para que el campo de contraseña esté visible.")
        time.sleep(2)
        
        print("Paso 6: Buscando y esperando a que el campo de contraseña esté presente.")
        password_field = wait.until(EC.visibility_of_element_located((By.ID, "password")))
        
        print("Paso 6.1: Ingresando contraseña...")
        password_field.send_keys("lu1ncd2021")

        print("Paso 7: Esperando y haciendo clic en el botón de login final.")
        login_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Sign In')]")))
        actions = ActionChains(driver)
        actions.move_to_element(login_button).click().perform()

        print("Paso 8: Esperando a que la URL cambie después del login...")
        wait.until(EC.url_changes("https://www.qrz.com/login"))
        
        print("Paso 9: Login exitoso. Esperando a que la página principal cargue...")
        time.sleep(5)
        
        try:
            print("Paso 9.1: Buscando el campo de búsqueda por ID 'tquery' o placeholder 'Search...' / 'Buscar'...")
            search_box = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@id='tquery'] | //input[@placeholder='Search...'] | //input[@placeholder='Buscar...']")))
        except Exception:
            search_box = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@placeholder='Search...'] | //input[@placeholder='Buscar...']")))
        
        print("Paso 9.2: Campo de búsqueda encontrado. Ingresando indicativo...")
        search_box.send_keys(indicativo)
        
        print("Paso 9.3: Buscando y haciendo clic en el botón de búsqueda...")
        search_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@type='submit' and (@value='Buscar' or @value='Search')]")))
        actions = ActionChains(driver)
        actions.move_to_element(search_button).click().perform()
        
        print("Paso 10: Esperando un tiempo prudente para la carga de los resultados.")
        time.sleep(5)

        print("Paso 11: Intentando extraer el nombre y el correo electrónico.")
        try:
            nombre_elemento = wait.until(EC.presence_of_element_located((By.XPATH, "//h1[@class='h4']/span[1]")))
            nombre_contacto = nombre_elemento.text.strip()
        except Exception:
            nombre_contacto = "Contacto"
            print("No se pudo encontrar el nombre del contacto.")

        try:
            print("Buscando el elemento que esconde el correo en inglés y español...")
            email_span = wait.until(EC.presence_of_element_located((By.XPATH, "//span[contains(text(), 'Use mouse to view..')] | //span[contains(text(), 'Usar el mouse para ver..')]")))
            
            actions = ActionChains(driver)
            actions.move_to_element(email_span).click().perform()
            
            time.sleep(2)
            
            print("Intentando encontrar el correo electrónico revelado por su ID 'eml'...")
            correo_electronico_elemento = wait.until(EC.presence_of_element_located((By.ID, "eml")))
            correo_electronico = correo_electronico_elemento.text.strip()
            
            print(f"Paso 12: Correo electrónico encontrado: {correo_electronico}")
        except Exception as e:
            print(f"No se pudo encontrar el correo electrónico. Error: {e}")
            correo_electronico = "No se pudo encontrar el correo."

    except Exception as e:
        print(f"Paso del script donde ocurrió un error: {e}")
        return render_template('error.html', mensaje=str(e))
    finally:
        driver.quit()
        print("Paso 13: El navegador se ha cerrado.")

    print("Paso 14: Redirigiendo a la página de envío de correo.")
    return render_template('enviar_correo.html', correo=correo_electronico, nombre=nombre_contacto)

@app.route('/enviar_correo', methods=['POST'])
def enviar_correo():
    try:
        destinatario = request.form['destinatario']
        asunto = request.form['asunto']
        cuerpo = request.form['cuerpo']

        mensaje = MIMEMultipart()
        mensaje['Subject'] = asunto
        mensaje['From'] = EMAIL_REMITENTE
        mensaje['To'] = destinatario
        
        mensaje.attach(MIMEText(cuerpo, 'plain'))
        
        if 'adjunto' in request.files:
            adjunto = request.files['adjunto']
            if adjunto.filename != '':
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(adjunto.read())
                encoders.encode_base64(part)
                part.add_header('Content-Disposition', f'attachment; filename={adjunto.filename}')
                mensaje.attach(part)
        
        print(f"Paso de envío de correo: Preparando mensaje para {destinatario}.")
        
        with smtplib.SMTP(EMAIL_SERVER, EMAIL_PORT) as server:
            server.starttls()
            server.login(EMAIL_REMITENTE, EMAIL_PASSWORD)
            server.send_message(mensaje)
        
        print("Paso de envío de correo: Mensaje enviado con éxito.")
        return render_template('exito.html')

    except Exception as e:
        print(f"Paso de envío de correo: Error al enviar el correo. {e}")
        return render_template('error.html', mensaje="No se pudo enviar el correo.")

if __name__ == '__main__':
    app.run(debug=True)