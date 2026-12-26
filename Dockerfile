FROM python:3.12-slim-trixie AS model
COPY fetch_model.py /fetch_model.py
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export SSL_CERT_FILE=/run/secrets/ca; fi; python /fetch_model.py

FROM python:3.12-slim-trixie
RUN apt-get update && apt-get install -y --no-install-recommends libcurl4t64 libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=model /opt/owl /opt/owl
RUN LD_LIBRARY_PATH=/opt/owl /opt/owl/llama-cli -m /opt/owl/mini.gguf -c 512 -t 1 -n 1 -no-cnv -p "Hello"
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; pip install --no-cache-dir -r requirements.txt && useradd --create-home dashboard
COPY --chown=dashboard:dashboard app.py insights.py .
COPY --chown=dashboard:dashboard results/ results/
USER dashboard
ENV PORT=8501 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
EXPOSE 8501
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s CMD python -c "import urllib.request,os;urllib.request.urlopen('http://localhost:'+os.environ['PORT']+'/_stcore/health',timeout=4)"
CMD ["sh","-c","exec python -m streamlit run app.py --server.headless=true --server.address=0.0.0.0 --server.port=$PORT"]
