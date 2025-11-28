# 🍃 AirSense IoT - Monitoramento Inteligente de Segurança e Conforto

> **Sistema IoT integrado para detecção de riscos (gás/fumaça) e monitoramento de conforto térmico com autenticação segura (MFA).**

O **AirSense IoT** é uma solução completa que conecta sensores físicos à nuvem. O sistema monitora vazamentos de gás inflamável e fumaça (MQ-2), além de temperatura e umidade (DHT11), enviando dados em tempo real para um Dashboard interativo acessível de qualquer lugar.

## 🔗 Links do Projeto

*   📱 **Linktree / Bio:** [Acesse aqui](http://linkbio.co/711271386ACYG)
*   🌐 **Dashboard Online (Render):** [Acesse o Sistema](https://airsense-dashboard.onrender.com/)
*   ⚡ **Simulação de Circuito (Wokwi):** [Ver Circuito Virtual](https://wokwi.com/projects/448712578640404481)

---

## ✨ Funcionalidades Principais

*   **Monitoramento de Segurança:** Detecção imediata de gases inflamáveis (GLP, Propano) e fumaça com alertas visuais (LEDs) e digitais.
*   **Conforto Ambiental:** Leitura precisa de Temperatura e Umidade relativa do ar.
*   **Dashboard em Tempo Real:** Interface web moderna (Streamlit) com gráficos dinâmicos e atualização automática (Auto-refresh).
*   **Segurança Avançada:** Sistema de Login com **Autenticação de Dois Fatores (MFA)** via Microsoft/Google Authenticator.
*   **Arquitetura em Nuvem:** Persistência de dados no **MongoDB Atlas** e comunicação via protocolo leve **MQTT**.

---

## 🛠️ Arquitetura do Sistema

O projeto funciona em 4 camadas conectadas:

1.  **Hardware (Edge):** ESP32-C3 lê os sensores e envia JSON via MQTT.
2.  **Mensageria:** Broker Público (HiveMQ) distribui as mensagens.
3.  **Backend (Coletor):** Script Python captura os dados e salva no MongoDB Atlas.
4.  **Frontend (Cloud):** Aplicação Streamlit hospedada no Render lê do banco e exibe os gráficos.

---

## 🧰 Lista de Materiais (Hardware)

*   **Microcontrolador:** ESP32-C3 Super Mini.
*   **Sensores:**
    *   MQ-2 (Gás Inflamável e Fumaça).
    *   DHT11 (Temperatura e Umidade).
*   **Indicadores:**
    *   1x LED Vermelho (Alerta de Perigo).
    *   1x LED Azul (Status Normal / Conexão).
    *   2x Resistores de 220Ω ou 330Ω.
    *   1x Resistor de 4.7kΩ ou 10kΩ (Pull-up para o DHT11, se necessário).
*   **Conexão:** Protoboard e Jumpers.

---

## 🚀 Como Executar o Projeto

### Pré-requisitos
*   [Arduino IDE](https://www.arduino.cc/en/software) instalado.
*   [Python 3.9+](https://www.python.org/) instalado.
*   Conta no [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) (Cluster gratuito).

### Passo 1: Configuração do Hardware (ESP32)
1.  Abra o código `.ino` na Arduino IDE.
2.  Instale as bibliotecas necessárias:
    *   `PubSubClient` (por Nick O'Leary)
    *   `ArduinoJson` (por Benoît Blanchon)
    *   `DHT sensor library` (por Adafruit)
3.  Configure suas credenciais de Wi-Fi no código:
    ```cpp
    const char* ssid = "SUA_REDE";
    const char* password = "SUA_SENHA";
    ```
4.  Carregue o código no ESP32.

### Passo 2: Configuração do Backend (Coletor de Dados)
O coletor é responsável por pegar os dados do MQTT e salvar no banco de dados.

1.  Clone este repositório.
2.  Instale as dependências:
    ```bash
    pip install -r requirements.txt
    ```
3.  Configure a variável de ambiente com a conexão do seu banco MongoDB Atlas:
    *   *Linux/Mac:* `export MONGO_URI="sua_string_conexao"`
    *   *Windows:* `set MONGO_URI="sua_string_conexao"`
4.  Execute o coletor localmente:
    ```bash
    python coletor.py
    ```
    *Mantenha este script rodando para alimentar o banco de dados.*

### Passo 3: Dashboard (Frontend)
Para rodar a interface visual localmente:

1.  Certifique-se que o `MONGO_URI` está configurado.
2.  Execute o Streamlit:
    ```bash
    streamlit run app.py
    ```
3.  Acesse `http://localhost:8501` no seu navegador.
4.  **Primeiro Acesso:** Vá na aba "Criar Conta", registre um usuário e escaneie o QR Code com seu app de autenticação (Google Authenticator ou Microsoft Authenticator).

---

## 📂 Estrutura de Arquivos

```
/
├── app.py              # Aplicação Dashboard (Streamlit)
├── coletor.py          # Script de Backend (MQTT -> MongoDB)
├── requirements.txt    # Dependências do Python
├── render.yaml         # Configuração de Deploy automático
├── README.md           # Documentação
└── firmware/
    └── esp32_code.ino  # Código C++ do Microcontrolador
```

---

## ☁️ Deploy Automático

Este projeto está configurado para deploy contínuo no **Render.com**.
O arquivo `render.yaml` gerencia a construção do ambiente e a execução do Streamlit.

**Nota:** Para o sistema funcionar 100% na nuvem, certifique-se de adicionar a variável de ambiente `MONGO_URI` nas configurações do serviço no painel do Render.

---

## 📄 Licença

Este projeto é open-source e está disponível sob a licença MIT. Sinta-se livre para usar, modificar e distribuir.

**Desenvolvido pela equipe AirSense IoT.**
