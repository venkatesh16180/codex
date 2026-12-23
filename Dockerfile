FROM public.ecr.aws/lambda/python:3.13

# CPU-only torch first, so sentence-transformers does not pull the CUDA build.
RUN pip install --no-cache-dir torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu

# The root lock file pins versions; pip rejects extras in a constraints file, so strip them.
COPY requirements.txt /tmp/req/requirements.txt
COPY cloud/requirements.txt /tmp/req/cloud.txt
RUN sed -E 's/^([A-Za-z0-9_.-]+)\[[^]]*\]/\1/' /tmp/req/requirements.txt > /tmp/req/constraints.txt \
 && sed -i 's/\r$//' /tmp/req/constraints.txt \
 && pip install --no-cache-dir -r /tmp/req/cloud.txt -c /tmp/req/constraints.txt

# Bake the embedding model into the image, then forbid downloads at run time.
ENV HF_HOME=/opt/hf
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')" \
 && chmod -R a+rX /opt/hf
ENV HF_HUB_OFFLINE=1

COPY persona.py embeddings.py config.py ${LAMBDA_TASK_ROOT}/
COPY cloud/ ${LAMBDA_TASK_ROOT}/cloud/

CMD ["cloud.handler.lambda_handler"]
