from flask import Flask, render_template, request, redirect, url_for, flash, session, make_response
from flask_sqlalchemy import SQLAlchemy
import os
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///c:/Users/kaike/OneDrive/Desktop/Projeto Procar 2.0/instance/site_novo.db'  # Caminho do banco de dados
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'chave_secreta'  # Necessário para usar sessões
db = SQLAlchemy(app)

# Modelos do banco de dados

class Lista(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome_lista = db.Column(db.String(100), nullable=False)
    data_criacao = db.Column(db.String(10), nullable=False)
    pedidos = db.relationship('Pedido', backref='lista', cascade="all, delete-orphan", lazy=True)

class Pedido(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    produto = db.Column(db.String(100), nullable=False)
    referencia = db.Column(db.String(100), nullable=False)
    quantidade = db.Column(db.Integer, nullable=False)
    valor = db.Column(db.Float, nullable=False)
    lista_id = db.Column(db.Integer, db.ForeignKey('lista.id'), nullable=False)

class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(50), nullable=False, unique=True)
    senha = db.Column(db.String(50), nullable=False)


# Inicializar banco de dados sempre que iniciar o Flask
with app.app_context():
    db.create_all()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/configuracoes', methods=['GET', 'POST'])
@login_required
def configuracoes():
    return render_template('configuracoes.html')

@app.route('/configuracoes/listas', methods=['GET', 'POST'])
@login_required
def configuracoes_listas():
    # Filtro: tenta pegar do GET, POST ou cookie
    data_filtro = request.args.get('data') or request.form.get('data') or request.cookies.get('data_filtro')
    mes_filtro = request.args.get('mes') or request.form.get('mes') or request.cookies.get('mes_filtro')
    listas_query = Lista.query
    mensagem = None
    # Prioriza filtro de data sobre mês
    if data_filtro:
        data_filtro = data_filtro.strip()
        mes_filtro = None  # Ignora filtro de mês se data está preenchida
        listas_query = listas_query.filter(Lista.data_criacao == data_filtro)
    elif mes_filtro:
        mes_filtro = mes_filtro.strip()
        listas_query = listas_query.filter(Lista.data_criacao.like(f'{mes_filtro}-%'))
    listas = listas_query.all()
    # Processa POST mantendo filtros
    if request.method == 'POST':
        print('POST recebido:', dict(request.form))
        acao = request.form.get('acao')
        tipo = request.form.get('tipo')
        lista_id = int(request.form.get('lista_id', -1))
        pedido_id = int(request.form.get('pedido_id', -1))
        if tipo == 'lista':
            lista = Lista.query.get_or_404(lista_id)
            if acao == 'editar':
                novo_nome = request.form.get('novo_nome')
                if novo_nome and novo_nome != lista.nome_lista:
                    lista.nome_lista = novo_nome
                    db.session.commit()
                    mensagem = 'Nome da lista alterado com sucesso!'
                elif not novo_nome:
                    mensagem = 'O nome da lista não pode ser vazio.'
                else:
                    mensagem = 'O nome da lista não foi alterado.'
            elif acao == 'apagar':
                db.session.delete(lista)
                db.session.commit()
                mensagem = 'Lista apagada com sucesso!'
        elif tipo == 'pedido':
            pedido = Pedido.query.get_or_404(pedido_id)
            if acao == 'editar':
                produto = request.form.get('produto')
                referencia = request.form.get('referencia')
                quantidade = request.form.get('quantidade')
                valor = request.form.get('valor')
                try:
                    pedido.produto = produto
                    pedido.referencia = referencia
                    pedido.quantidade = int(quantidade)
                    pedido.valor = float(valor)
                    db.session.commit()
                    mensagem = 'Pedido alterado com sucesso!'
                except Exception:
                    mensagem = 'Erro ao editar pedido. Verifique os campos.'
            elif acao == 'apagar':
                db.session.delete(pedido)
                db.session.commit()
                mensagem = 'Pedido apagado com sucesso!'
        # Redireciona mantendo filtros e mensagem
        filtro_args = {}
        if data_filtro:
            filtro_args['data'] = data_filtro
        if mes_filtro:
            filtro_args['mes'] = mes_filtro
        if mensagem:
            filtro_args['mensagem'] = mensagem
        resp = make_response(redirect(url_for('configuracoes_listas', **filtro_args)))
        # Salva filtro em cookie
        if data_filtro:
            resp.set_cookie('data_filtro', data_filtro, max_age=60*60*24*30)
            resp.set_cookie('mes_filtro', '', expires=0)  # Limpa mês se data está preenchida
        elif mes_filtro:
            resp.set_cookie('mes_filtro', mes_filtro, max_age=60*60*24*30)
            resp.set_cookie('data_filtro', '', expires=0)  # Limpa data se mês está preenchido
        return resp
    mensagem = request.args.get('mensagem')
    resp = make_response(render_template('configuracoes_listas.html', listas=listas, mensagem=mensagem, data_filtro=data_filtro, mes_filtro=mes_filtro))
    # Salva filtro em cookie ao acessar por GET
    if data_filtro:
        resp.set_cookie('data_filtro', data_filtro, max_age=60*60*24*30)
        resp.set_cookie('mes_filtro', '', expires=0)  # Limpa mês se data está preenchida
    elif mes_filtro:
        resp.set_cookie('mes_filtro', mes_filtro, max_age=60*60*24*30)
        resp.set_cookie('data_filtro', '', expires=0)  # Limpa data se mês está preenchido
    return resp

@app.route('/configuracoes/usuario', methods=['GET', 'POST'])
@login_required
def configuracoes_usuario():
    erro_login = None
    usuario_id = session.get('usuario_id')
    usuario = Usuario.query.get_or_404(usuario_id)
    if request.method == 'POST':
        senha_atual = request.form.get('senha_atual')
        nova_senha = request.form.get('nova_senha')
        novo_nome = request.form.get('novo_nome')
        if usuario.senha != senha_atual:
            erro_login = 'Senha atual incorreta.'
        elif Usuario.query.filter(Usuario.nome == novo_nome, Usuario.id != usuario_id).first():
            erro_login = 'Nome de usuário já existe.'
        else:
            usuario.nome = novo_nome
            usuario.senha = nova_senha
            db.session.commit()
            session['usuario_nome'] = novo_nome
            return redirect(url_for('configuracoes_usuario'))
    return render_template('configuracoes_usuario.html', usuario=usuario, erro_login=erro_login)

@app.route('/')
@login_required
def index():
    # Filtro: tenta pegar do GET ou cookie
    data_filtro = request.args.get('data') or request.cookies.get('data_filtro')
    mes_filtro = request.args.get('mes') or request.cookies.get('mes_filtro')
    listas_query = Lista.query
    if data_filtro:
        data_filtro = data_filtro.strip()
        mes_filtro = None  # Ignora filtro de mês se data está preenchida
        listas_query = listas_query.filter(Lista.data_criacao == data_filtro)
    elif mes_filtro:
        mes_filtro = mes_filtro.strip()
        listas_query = listas_query.filter(Lista.data_criacao.like(f'{mes_filtro}-%'))
    listas = listas_query.all()
    # Adiciona atributo para exibir data no formato brasileiro
    for lista in listas:
        try:
            lista.data_criacao_br = datetime.strptime(lista.data_criacao, '%Y-%m-%d').strftime('%d/%m/%Y')
        except Exception:
            lista.data_criacao_br = lista.data_criacao
    resp = make_response(render_template('index.html', listas=listas, data_filtro=data_filtro, mes_filtro=mes_filtro))
    # Salva filtro em cookie ao acessar por GET
    if data_filtro:
        resp.set_cookie('data_filtro', data_filtro, max_age=60*60*24*30)
        resp.set_cookie('mes_filtro', '', expires=0)  # Limpa mês se data está preenchida
    elif mes_filtro:
        resp.set_cookie('mes_filtro', mes_filtro, max_age=60*60*24*30)
        resp.set_cookie('data_filtro', '', expires=0)  # Limpa data se mês está preenchido
    return resp

@app.route('/nova_lista', methods=['GET', 'POST'])
@login_required
def nova_lista():
    if request.method == 'POST':
        nome_lista = request.form['nome_lista']
        # Salva data no formato yyyy-mm-dd
        data_criacao = datetime.now().strftime('%Y-%m-%d')
        nova_lista = Lista(nome_lista=nome_lista, data_criacao=data_criacao)
        db.session.add(nova_lista)
        db.session.commit()
        return redirect(url_for('index'))
    return render_template('nova_lista.html')

@app.route('/novo_pedido/<int:lista_id>', methods=['GET', 'POST'])
@login_required
def novo_pedido(lista_id):
    lista = Lista.query.get_or_404(lista_id)
    if request.method == 'POST':
        produto = request.form['produto']
        referencia = request.form['referencia']
        quantidade = int(request.form['quantidade'])
        valor = float(request.form['valor'])
        novo_pedido = Pedido(produto=produto, referencia=referencia, quantidade=quantidade, valor=valor, lista=lista)
        db.session.add(novo_pedido)
        db.session.commit()
        return redirect(url_for('listar_pedidos', lista_id=lista_id))
    return render_template('novo_pedido.html', lista_id=lista_id, nome_lista=lista.nome_lista)


@app.route('/pedidos/<int:lista_id>')
@login_required
def listar_pedidos(lista_id):
    lista = Lista.query.get_or_404(lista_id)
    data_filtro = request.args.get('data')
    pedidos_query = Pedido.query.filter_by(lista_id=lista.id)
    if data_filtro:
        # Remove espaços e força formato
        data_filtro = data_filtro.strip()
        pedidos_query = pedidos_query.filter(Pedido.data_criacao == data_filtro)
    pedidos = pedidos_query.all()
    # Calcular valor total dos pedidos
    valor_total = sum(p.quantidade * p.valor for p in pedidos)
    return render_template('pedidos.html', pedidos=pedidos, nome_lista=lista.nome_lista, valor_total=valor_total)

@app.route('/imprimir_pedidos/<int:lista_id>')
@login_required
def imprimir_pedidos(lista_id):
    from datetime import datetime
    lista = Lista.query.get_or_404(lista_id)
    pedidos = Pedido.query.filter_by(lista_id=lista.id).all()
    valor_total = sum(p.quantidade * p.valor for p in pedidos)
    data_impressao = datetime.now().strftime('%d/%m/%Y %H:%M')
    return render_template('imprimir_pedidos.html', pedidos=pedidos, nome_lista=lista.nome_lista, data_impressao=data_impressao, valor_total=valor_total)

@app.route('/login', methods=['GET', 'POST'])
def login():
    erro = None
    if request.method == 'POST':
        nome = request.form['nome']
        senha = request.form['senha']
        usuario = Usuario.query.filter_by(nome=nome, senha=senha).first()
        if usuario:
            session['usuario_id'] = usuario.id
            session['usuario_nome'] = usuario.nome
            return redirect(url_for('index'))
        else:
            erro = 'Usuário ou senha incorretos.'
    return render_template('login.html', erro=erro)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/registrar', methods=['GET', 'POST'])
def registrar():
    erro = None
    if request.method == 'POST':
        nome = request.form['nome']
        senha = request.form['senha']
        if Usuario.query.count() >= 3:
            erro = 'Limite de 3 usuários atingido.'
        elif Usuario.query.filter_by(nome=nome).first():
            erro = 'Nome de usuário já existe.'
        else:
            novo_usuario = Usuario(nome=nome, senha=senha)
            db.session.add(novo_usuario)
            db.session.commit()
            return redirect(url_for('login'))
    return render_template('registrar.html', erro=erro)

if __name__ == '__main__':
    import sys
    if '--public' in sys.argv:
        app.run(host='0.0.0.0', port=5000, debug=True)
    else:
        app.run(debug=True)

