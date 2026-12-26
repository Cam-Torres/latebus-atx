# Step 1: build the website
FROM node:lts-slim AS site
WORKDIR /site
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Step 2: the finished app, with only Python and the built site
FROM python:3-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY latebus/ latebus/
COPY --from=site /site/dist web/dist
RUN useradd app && mkdir data && chown app data
USER app
ENV HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1
# Pack a finished timetable, so the site shows buses soon after it wakes up.
# If CapMetro can't be reached now, the site makes the timetable when it starts.
RUN python -m latebus.timetable || echo "No timetable packed"
CMD ["python", "-m", "latebus.server"]
