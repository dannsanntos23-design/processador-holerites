import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import os

SMTP_SERVER = "smtps.uol.com.br"
SMTP_PORT = 465 # SSL

def send_email(to_email, subject, body, attachment_path, from_email, password):
    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = to_email
    msg['Subject'] = subject
    
    msg.attach(MIMEText(body, 'plain'))
    
    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            part = MIMEApplication(f.read(), Name=os.path.basename(attachment_path))
            part['Content-Disposition'] = f'attachment; filename="{os.path.basename(attachment_path)}"'
            msg.attach(part)
            
    try:
        server = smtplib.SMTP_SSL("smtps.uhserver.com", 465)
        server.login(from_email, password)
        server.send_message(msg)
        server.quit()
        return True, "Enviado com sucesso"
    except Exception as e:
        return False, str(e)
