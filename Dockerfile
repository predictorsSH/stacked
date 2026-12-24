FROM public.ecr.aws/lambda/python:3.13

COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /bin/uv

COPY pyproject.toml uv.lock ./
RUN uv export --frozen --no-dev --no-emit-project -o requirements.txt \
    && uv pip install -r requirements.txt --target "${LAMBDA_TASK_ROOT}"

COPY src/stacked "${LAMBDA_TASK_ROOT}/stacked"

CMD ["stacked.handler.handler"]
