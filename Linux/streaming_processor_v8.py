import os
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, udf
from pyspark.sql.types import StringType, FloatType, StructType, StructField
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# --- CONFIGURACIÓN DE RUTAS ABSOLUTAS ---
# Obtenemos la ruta base donde se encuentra este script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LANDING_ZONE = os.path.join(BASE_DIR, "landing_zone")
ARCHIVE_ZONE = os.path.join(BASE_DIR, "archive")
PROCESSED_ZONE = os.path.join(BASE_DIR, "processed_data")
CHECKPOINT_DIR = os.path.join(BASE_DIR, "checkpoints")

# 1. Iniciar Sesión de Spark optimizada para Orange Pi 5 Pro Max
spark = SparkSession.builder \
    .appName("GuardianRealTimeSentiment") \
    .config("spark.executor.memory", "4g") \
    .getOrCreate()

# 2. ESQUEMA COMPLETO (Contrato de Datos)
schema = StructType([
    StructField("webTitle", StringType(), True),
    StructField("webUrl", StringType(), True),
    StructField("sectionName", StringType(), True),
    StructField("fields", StructType([
        StructField("bodyText", StringType(), True)
    ]), True)
])

# 3. ANALÍTICA DE SENTIMIENTO (UDF)
analyzer = SentimentIntensityAnalyzer()

def analyze_sentiment(text):
    if text is None or text.strip() == "":
        return 0.0
    return analyzer.polarity_scores(str(text))['compound']

sentiment_udf = udf(analyze_sentiment, FloatType())

# 4. LECTURA DEL STREAM (Configuración Robusta)
df_raw = spark.readStream \
    .option("multiLine", "true") \
    .option("cleanSource", "archive") \
    .option("sourceArchiveDir", ARCHIVE_ZONE) \
    .option("maxFilesPerTrigger", 1) \
    .schema(schema) \
    .json(LANDING_ZONE)

# 5. TRANSFORMACIÓN Y APLANADO
df_sentiment = df_raw.select(
    col("webTitle").alias("title"),
    col("webUrl").alias("url"),
    col("sectionName").alias("section"),
    col("fields.bodyText").alias("body_content"),
    sentiment_udf(col("fields.bodyText")).alias("sentiment_score")
)

# 6. ESCRITURA DUAL (Con Checkpoints Separados)

# Sink 1: Guardado en Parquet (Capa Silver para el Reporter)
query_parquet = df_sentiment.writeStream \
    .outputMode("append") \
    .format("parquet") \
    .option("path", PROCESSED_ZONE) \
    .option("checkpointLocation", os.path.join(CHECKPOINT_DIR, "parquet")) \
    .trigger(processingTime='10 seconds') \
    .start()

# Sink 2: Visualización en Tiempo Real (Consola)
query_console = df_sentiment.select("title", "sentiment_score").writeStream \
    .outputMode("append") \
    .format("console") \
    .option("truncate", "false") \
    .option("checkpointLocation", os.path.join(CHECKPOINT_DIR, "console")) \
    .trigger(processingTime='10 seconds') \
    .start()

print(f"[*] Pipeline V8 Activo.")
print(f"[*] Monitoreando Landing: {LANDING_ZONE}")
print(f"[*] Archivos se moverán a: {ARCHIVE_ZONE}")

# Mantener vivos ambos hilos de ejecución
spark.streams.awaitAnyTermination()
