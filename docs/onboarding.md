# Onboarding Rápido

1. **Clona el repo e instala dependencias**
   ```bash
   git clone <repo>
   cd InvoiceCodex
   python -m venv .venv && source .venv/bin/activate
   pip install -r backend/requirements.txt
   pip install -r backend/requirements-dev.txt  # pytest, moto
   ```
   _Nota_: el backend depende de Pydantic 2.7+, por lo que conviene reinstalar tu venv si venías de una versión anterior.
2. **Configura credenciales AWS**
   - Usa tu `~/.aws/credentials` con el perfil apropiado.
   - Exporta `AWS_PROFILE` o úsalo al correr CDK.
3. **Levanta infraestructura de QA**
   ```bash
   cd cdk
   python -m venv .cdk && source .cdk/bin/activate
   pip install -r requirements.txt
   cdk bootstrap --profile <profile>   # primera vez
   cdk deploy -c env=qa --profile <profile>
   ```
4. **Endpoints disponibles**
   - Obtén el URL base del `cdk deploy` (termina en `.../<env>/`). Usa `POST /users` para crear el primer usuario.
   - Autentícate contra Cognito y usa el token para el resto.
   - `/auth/login` y `/auth/logout` están expuestos para autenticación basada en credenciales/tokens vía API.
5. **Debug**
   - Activa logs de servicio con `logger.setLevel("DEBUG")` (ver `src/observability.py`).
   - Usa `sam local start-api` si deseas emular API Gateway localmente.
6. **Testing**
   - Ejecuta `pytest backend/tests` para validar los servicios DynamoDB/Cognito mockeados con `moto`.
