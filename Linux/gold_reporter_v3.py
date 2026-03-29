import pandas as pd
import matplotlib.pyplot as plt
from wordcloud import WordCloud, STOPWORDS
import telebot
import os

# --- CONFIG ---
PROCESSED_PATH = "processed_data"
TOKEN = "TOKEN TELEGRAM"
CHAT_ID = "CHAT ID"
bot = telebot.TeleBot(TOKEN)

def generate_visuals(df, sentiment_type):
    """Genera nubes de palabras (Rojas para negativo, Verdes para positivo)"""
    if sentiment_type == "negative":
        text_data = df[df['sentiment_score'] < -0.4]['body_content']
        color, file_name = 'Reds', 'toxic_cloud.png'
    else:
        text_data = df[df['sentiment_score'] > 0.4]['body_content']
        color, file_name = 'Greens', 'positive_cloud.png'

    all_text = " ".join(text_data.astype(str))
    if all_text.strip():
        wordcloud = WordCloud(width=800, height=400, background_color='black',
                              colormap=color, stopwords=set(STOPWORDS)).generate(all_text)
        plt.figure(figsize=(10, 5)); plt.imshow(wordcloud); plt.axis('off')
        plt.savefig(file_name, bbox_inches='tight'); plt.close()
        return True
    return False

def generate_advanced_report():
    df = pd.read_parquet(PROCESSED_PATH)

    # 1. Calcular promedio de felicidad por pilar
    pillar_stats = df.groupby('section')['sentiment_score'].mean()

    # --- TOP 5 MÁS FELICES ---
    top_5_pillars = pillar_stats.nlargest(5)
    report = "🌟 *TOP 5: PILARES MÁS FELICES*\n"
    for section, avg_score in top_5_pillars.items():
        # Buscamos la mejor noticia de este pilar
        best_news = df[df['section'] == section].sort_values('sentiment_score', ascending=False).iloc[0]
        report += f"\n🟢 *{section}* (Avg: `{avg_score:.2f}`)\n"
        report += f"└ 🏆 {best_news['title']}\n"
        report += f"└ 🔗 [Ver noticia]({best_news['url']})\n"

    report += "\n" + "—"*15 + "\n"

    # --- BOTTOM 5 MENOS FELICES ---
    bottom_5_pillars = pillar_stats.nsmallest(5)
    report += "\n💀 *BOTTOM 5: PILARES MÁS NEGATIVOS*\n"
    for section, avg_score in bottom_5_pillars.items():
        # Buscamos la peor noticia de este pilar
        worst_news = df[df['section'] == section].sort_values('sentiment_score', ascending=True).iloc[0]
        report += f"\n🔴 *{section}* (Avg: `{avg_score:.2f}`)\n"
        report += f"└ 📉 {worst_news['title']}\n"
        report += f"└ 🔗 [Ver noticia]({worst_news['url']})\n"

    # Generar Nubes
    has_neg = generate_visuals(df, "negative")
    has_pos = generate_visuals(df, "positive")

    return report, has_neg, has_pos

if __name__ == "__main__":
    print("[*] Procesando Reporte Gold V3...")
    try:
        mensaje, neg, pos = generate_advanced_report()
        bot.send_message(CHAT_ID, mensaje, parse_mode="Markdown", disable_web_page_preview=True)

        if neg:
            with open('toxic_cloud.png', 'rb') as f:
                bot.send_photo(CHAT_ID, f, caption="🔥 *Temas de conflicto detectados*")
        if pos:
            with open('positive_cloud.png', 'rb') as f:
                bot.send_photo(CHAT_ID, f, caption="✨ *Temas positivos detectados*")

        print("[OK] Reporte enviado con éxito.")
    except Exception as e:
        print(f"[ERROR] {e}")
