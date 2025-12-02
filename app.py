import streamlit as st
import pymongo
import pandas as pd
import plotly.graph_objs as go
from plotly.subplots import make_subplots
import pyotp
import qrcode
import hashlib
from datetime import datetime
import io
import time
from streamlit_autorefresh import st_autorefresh
import os

# =========== Configurações da Página =============

MONGO_URI = os.getenv("MONGO_URI")

if not MONGO_URI:
    st.error("ERRO CRÍTICO: A variável de ambiente 'MONGO_URI' não foi configurada no Render!")
    st.stop()
    
DB_NAME = "airsense_iot_db"

st.set_page_config(
    page_title="AirSense IoT",
    page_icon="🍃",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========== Estilização (CSS - Tema Pastel/Acessível) =============
st.markdown("""
<style>
    /* Forçar Fundo Claro e Fontes Escuras */
    .stApp {
        background-color: #FFFFFF;
        color: #263238;
    }
    
    /* Estilo dos Cards de Métricas */
    div[data-testid="stMetric"] {
        background-color: #F1F8E9; /* Verde Pastel Muito Claro */
        border: 1px solid #C5E1A5; /* Borda Verde Suave */
        padding: 15px;
        border-radius: 15px;
        box-shadow: 2px 2px 5px rgba(0,0,0,0.05);
        color: #263238;
    }
    
    /* Títulos e Textos */
    h1, h2, h3 {
        color: #2E7D32 !important; /* Verde Floresta para títulos */
    }
    
    /* Sidebar */
    section[data-testid="stSidebar"] {
        background-color: #E1F5FE; /* Azul Pastel Claro */
    }
    
    /* Botões */
    div.stButton > button:first-child {
        background-color: #A5D6A7; /* Verde Pastel */
        color: #1B5E20;
        border: none;
        border-radius: 8px;
        font-weight: bold;
    }
    div.stButton > button:first-child:hover {
        background-color: #81C784;
        border: 1px solid #66BB6A;
    }

    /* Mensagens de Erro/Sucesso */
    div[data-testid="stToast"] {
        background-color: #A5D6A7;
        color: #1B5E20;
    }
    
    /* Abas */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: #F1F8E9;
        border-radius: 4px 4px 0px 0px;
        gap: 1px;
        padding-top: 10px;
        padding-bottom: 10px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF;
        border-bottom: 2px solid #2E7D32;
    }
</style>
""", unsafe_allow_html=True)

# Conexão com Banco
@st.cache_resource
def init_connection():
    return pymongo.MongoClient(MONGO_URI)

try:
    mongo_client = init_connection()
    db = mongo_client[DB_NAME]
    col_users = db["users"]
    col_sensor = db["sensor_data"]
except Exception as e:
    st.error(f"Erro ao conectar no MongoDB Atlas: {e}")
    st.stop()

# =========== Funções Auxiliares =============
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def carregar_dados(limit=100):
    # Busca os dados
    cursor = col_sensor.find().sort("timestamp", -1).limit(limit)
    df = pd.DataFrame(list(cursor))
    
    if not df.empty:
        # === CORREÇÃO DO ERRO DO PYARROW/OBJECTID ===
        # Converte a coluna _id (que é ObjectId) para string
        if '_id' in df.columns:
            df['_id'] = df['_id'].astype(str)
            
        df = df.sort_values("timestamp")
    return df

# =========== Página de Login =============
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = ""

def login_page():
    # Centralizando na tela (coluna do meio ocupa 50% da largura, laterais 25%)
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        # --- LÓGICA DE REDIMENSIONAMENTO DA LOGO (1/3) ---
        # Criamos 3 sub-colunas iguais dentro da coluna de login.
        # A imagem ficará apenas na coluna do meio.
        c_esq, c_meio, c_dir = st.columns([1, 1, 1])
        
        with c_meio:
            try:
                st.image("logo.png", use_container_width=True)
            except Exception:
                # Fallback caso a imagem não carregue
                st.warning("Logo não encontrada")
                st.markdown("<h1 style='text-align: center;'>🍃 AirSense IoT</h1>", unsafe_allow_html=True)
        # -------------------------------------------------
        
        st.info("Sistema de Monitoramento Inteligente da Qualidade do Ar")
        
        tab_login, tab_registro = st.tabs(["🔐 Acessar", "📝 Criar Conta"])
        
        with tab_login:
            username = st.text_input("Email / Usuário", key="login_user")
            password = st.text_input("Senha", type="password", key="login_pass")
            otp_code = st.text_input("Código Authenticator (6 dígitos)")
            
            if st.button("Entrar", use_container_width=True):
                user = col_users.find_one({"username": username})
                if user and user['password'] == hash_password(password):
                    totp = pyotp.TOTP(user['mfa_secret'])
                    if totp.verify(otp_code):
                        st.session_state.logged_in = True
                        st.session_state.username = username
                        st.toast(f"Bem-vindo de volta, {username}!", icon="🌿")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Código MFA inválido.")
                else:
                    st.error("Dados incorretos.")

        with tab_registro:
            new_user = st.text_input("Novo Email")
            new_pass = st.text_input("Nova Senha", type="password")
            
            if st.button("Gerar QR Code de Segurança"):
                if col_users.find_one({"username": new_user}):
                    st.warning("Usuário já existe.")
                else:
                    secret = pyotp.random_base32()
                    uri = pyotp.totp.TOTP(secret).provisioning_uri(name=new_user, issuer_name="AirSense-IoT")
                    img = qrcode.make(uri)
                    img_byte_arr = io.BytesIO()
                    img.save(img_byte_arr, format='PNG')
                    
                    st.image(img_byte_arr, caption="Escaneie no Microsoft/Google Authenticator")
                    st.session_state.temp_reg = {"u": new_user, "p": hash_password(new_pass), "s": secret}
            
            if 'temp_reg' in st.session_state:
                if st.button("Finalizar Cadastro"):
                    col_users.insert_one({
                        "username": st.session_state.temp_reg['u'],
                        "password": st.session_state.temp_reg['p'],
                        "mfa_secret": st.session_state.temp_reg['s'],
                        "created_at": datetime.now()
                    })
                    st.success("Cadastro realizado! Faça login na aba ao lado.")
                    del st.session_state.temp_reg

# =========== Dashboard Principal =============
def dashboard_page():
    # --- Auto-Refresh (5s) ---
    count = st_autorefresh(interval=5000, key="datarefresh")

    # --- Sidebar ---
    with st.sidebar:
        st.title("Painel de Controle")
        st.write(f"Olá, **{st.session_state.username}** 👋")
        st.divider()
        
        st.markdown("### Configurações")
        pontos_grafico = st.slider("Histórico (pontos)", 20, 500, 100)
        
        st.divider()
        if st.button("Sair do Sistema", use_container_width=True):
            st.session_state.logged_in = False
            st.rerun()
        
        st.caption(f"Atualizado às: {datetime.now().strftime('%H:%M:%S')}")

    # --- Dados ---
    df = carregar_dados(limit=pontos_grafico)

    if df.empty:
        st.warning("⏳ Aguardando dados dos sensores... Verifique se o coletor está ativo.")
        return

    ultimo = df.iloc[-1]

    # --- Alertas ---
    if ultimo['status'] == "GAS_DETECTADO":
        st.error("🚨 **ALERTA CRÍTICO:** DETECÇÃO DE FUMAÇA OU GÁS! VERIFIQUE O LOCAL.", icon="🔥")
    else:
        st.success("✅ **STATUS SEGURO:** Ambiente monitorado e sem riscos detectados.", icon="🛡️")

    # --- Cards (KPIs) ---
    st.markdown("### Monitoramento em Tempo Real")
    k1, k2, k3, k4 = st.columns(4)
    
    # Cores personalizadas para os deltas
    k1.metric("Nível de Fumaça/Gás", int(ultimo['valor_analogico']), delta_color="inverse") 
    
    # Lógica simples para delta de temperatura
    delta_temp = 0
    if len(df) > 1:
        delta_temp = ultimo['temperatura'] - df.iloc[-2]['temperatura']
    
    k2.metric("Temperatura", f"{ultimo['temperatura']} °C", f"{delta_temp:.1f} °C")
    k3.metric("Umidade", f"{ultimo['umidade']} %")
    
    status_label = "NORMAL" if ultimo['status'] != "GAS_DETECTADO" else "PERIGO"
    k4.metric("Status Geral", status_label)

    # --- Gráficos ---
    tab_realtime, tab_history = st.tabs(["📈 Gráficos Visuais", "📋 Dados Brutos"])

    with tab_realtime:
        fig = make_subplots(specs=[[{"secondary_y": True}]])

        # Linha de Gás (Verde Pastel ou Vermelho se perigo)
        cor_gas = '#EF5350' if ultimo['status'] == "GAS_DETECTADO" else '#66BB6A' # Vermelho ou Verde
        fig.add_trace(
            go.Scatter(x=df['timestamp'], y=df['valor_analogico'], name="Gás/Fumaça", fill='tozeroy', 
                       line=dict(color=cor_gas)),
            secondary_y=False
        )
        
        # Linha de Temperatura (Laranja suave)
        fig.add_trace(
            go.Scatter(x=df['timestamp'], y=df['temperatura'], name="Temp (°C)", 
                       line=dict(color='#FFB74D', width=2, dash='solid')),
            secondary_y=True
        )

        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', # Fundo transparente para integrar com o app
            plot_bgcolor='rgba(255,255,255,0.8)',
            height=450,
            hovermode="x unified",
            margin=dict(l=20, r=20, t=40, b=20),
            legend=dict(orientation="h", y=1.1)
        )
        # Configuração de eixos
        fig.update_yaxes(title_text="Nível Analógico", secondary_y=False, showgrid=True, gridcolor='#E0E0E0')
        fig.update_yaxes(title_text="Temperatura (°C)", secondary_y=True, showgrid=False)
        fig.update_xaxes(showgrid=True, gridcolor='#E0E0E0')

        st.plotly_chart(fig, use_container_width=True)

    with tab_history:
        st.markdown("### Registro Detalhado")
        # Correção do aviso use_container_width -> width="stretch"
        st.dataframe(
            df.sort_values("timestamp", ascending=False).drop(columns=['_id'], errors='ignore'), 
            width=2000, # Força largura total de forma compatível
            column_config={
                "timestamp": st.column_config.DatetimeColumn("Horário", format="DD/MM/YYYY HH:mm:ss"),
                "valor_analogico": "Nível Gás",
                "temperatura": st.column_config.NumberColumn("Temp (°C)", format="%.1f"),
                "umidade": st.column_config.NumberColumn("Umid (%)", format="%.1f"),
                "status": "Estado"
            }
        )

# =========== Execução =============
if st.session_state.logged_in:
    dashboard_page()
else:
    login_page()