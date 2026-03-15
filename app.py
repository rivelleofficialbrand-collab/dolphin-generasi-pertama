import streamlit as st
import pandas as pd
import plotly.graph_objs as go
import yfinance as yf
import numpy as np
from datetime import datetime, timedelta

# Konfigurasi halaman
st.set_page_config(page_title="Dolphin", page_icon="🐬", layout="wide")

# Dark mode sederhana
st.markdown("""
<style>
    .stApp {background-color: #0E1117; color: #FAFAFA;}
    .signal-card {
        background-color: #1E1E1E;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid;
        margin: 1rem 0;
    }
    .buy { border-left-color: #00FF00; }
    .sell { border-left-color: #FF4B4B; }
    .wait { border-left-color: #FFA500; }
</style>
""", unsafe_allow_html=True)

st.title("🐬 Dolphin - Analisis Forex Sederhana")

# Sidebar
with st.sidebar:
    st.header("Pengaturan")
    pair = st.selectbox("Pair Forex", ["EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCAD"], index=0)
    timeframe = st.selectbox("Timeframe", ["15m", "30m", "1h"], index=1)
    use_dummy = st.checkbox("Gunakan data dummy (jika data gagal)")
    refresh = st.button("Refresh Data")

# Fungsi ambil data dari Yahoo Finance dengan fallback
@st.cache_data(ttl=60)  # cache 1 menit
def get_data(pair, interval):
    try:
        ticker = f"{pair}=X"
        # Yahoo Finance butuh interval yang tepat
        interval_map = {
            "15m": "15m",
            "30m": "30m",
            "1h": "60m"
        }
        # Periode: 5d cukup untuk 30m
        df = yf.download(ticker, period="5d", interval=interval_map.get(interval, "30m"), progress=False)
        if df.empty:
            return None
        df.columns = ['open', 'high', 'low', 'close', 'volume']
        return df
    except Exception as e:
        st.error(f"Error Yahoo Finance: {e}")
        return None

# Fungsi buat data dummy
def generate_dummy_data(periods=200, interval_minutes=30):
    end = datetime.now()
    start = end - timedelta(minutes=periods*interval_minutes)
    dates = pd.date_range(start, end, periods=periods, freq=f"{interval_minutes}min")
    
    # Simulasi harga random walk
    np.random.seed(42)
    returns = np.random.randn(periods) * 0.001
    price = 1.1000 + np.cumsum(returns)
    
    df = pd.DataFrame({
        'open': price + np.random.randn(periods) * 0.0002,
        'high': price + np.abs(np.random.randn(periods)) * 0.0005,
        'low': price - np.abs(np.random.randn(periods)) * 0.0005,
        'close': price,
        'volume': np.random.randint(1000, 10000, periods)
    }, index=dates)
    return df

# Main area
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader(f"Chart {pair} - {timeframe}")
    
    # Ambil data
    if use_dummy:
        df = generate_dummy_data()
        st.info("Menggunakan data dummy untuk testing")
    else:
        df = get_data(pair, timeframe)
        if df is None:
            st.warning("Gagal mengambil data real. Centang 'Gunakan data dummy' untuk testing.")
            df = generate_dummy_data()
            st.info("Menampilkan data dummy sementara")
    
    if df is not None and not df.empty:
        # Hitung MA20
        df['MA20'] = df['close'].rolling(window=20).mean()
        
        # Plot candlestick
        fig = go.Figure()
        fig.add_trace(go.Candlestick(
            x=df.index,
            open=df['open'],
            high=df['high'],
            low=df['low'],
            close=df['close'],
            name='OHLC',
            showlegend=False
        ))
        fig.add_trace(go.Scatter(
            x=df.index, y=df['MA20'],
            line=dict(color='orange', width=2),
            name='MA20'
        ))
        
        fig.update_layout(
            template='plotly_dark',
            height=500,
            xaxis_rangeslider_visible=False,
            margin=dict(l=0, r=0, t=30, b=0)
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Simpan data di session
        st.session_state['current_data'] = df
        st.session_state['current_pair'] = pair
    else:
        st.error("Tidak ada data untuk ditampilkan")
        if st.button("Coba Lagi"):
            st.rerun()

with col2:
    st.subheader("Analisis AI")
    
    if st.button("Analisis Sekarang", type="primary", use_container_width=True):
        if 'current_data' in st.session_state:
            df = st.session_state['current_data']
            latest = df.iloc[-1]
            prev = df.iloc[-2] if len(df) > 1 else latest
            
            # Rule sederhana
            score = 0
            reasons = []
            
            # MA20
            if latest['close'] > latest['MA20']:
                score += 1
                reasons.append("Harga di atas MA20")
            else:
                score -= 1
                reasons.append("Harga di bawah MA20")
            
            # Momentum
            change = (latest['close'] - prev['close']) / prev['close'] * 100
            if change > 0.1:
                score += 0.5
                reasons.append(f"Momentum +{change:.2f}%")
            elif change < -0.1:
                score -= 0.5
                reasons.append(f"Momentum {change:.2f}%")
            
            # Keputusan
            if score >= 1:
                decision = "BUY"
                color = "#00FF00"
            elif score <= -1:
                decision = "SELL"
                color = "#FF4B4B"
            else:
                decision = "WAIT"
                color = "#FFA500"
            
            # Tampilkan
            st.markdown(f"""
            <div class="signal-card" style="border-left-color: {color};">
                <h3>Keputusan: {decision}</h3>
                <p>{' | '.join(reasons)}</p>
                <p>Harga: {latest['close']:.5f}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Simpan riwayat
            if 'signals' not in st.session_state:
                st.session_state.signals = []
            st.session_state.signals.append({
                'time': datetime.now().strftime('%H:%M'),
                'pair': st.session_state['current_pair'],
                'decision': decision,
                'price': latest['close']
            })
        else:
            st.warning("Ambil data dulu dengan klik refresh")
    
    st.divider()
    st.subheader("Riwayat Sinyal")
    if 'signals' in st.session_state and st.session_state.signals:
        for sig in st.session_state.signals[-5:][::-1]:
            st.markdown(f"**{sig['pair']}** {sig['decision']} @ {sig['price']:.5f}  _{sig['time']}_")
    else:
        st.caption("Belum ada sinyal")