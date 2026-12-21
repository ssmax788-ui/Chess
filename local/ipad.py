from app import app, send_file, threading, refresh
@app.get('/SSMax788.zip')
def download():
    return send_file('SSMax788.zip',as_attachment=True)
@app.after_request
def links(response):
    if response.mimetype=='text/html' and response.status_code==200:
        response.direct_passthrough=False
        response.set_data(response.get_data(as_text=True).replace('</header>','<a href="/SSMax788.zip" download>Скачать ZIP · 30 МБ</a></header>'))
    return response
if __name__=='__main__':
    threading.Thread(target=refresh,daemon=True).start()
    app.run(host='0.0.0.0',port=3000)
