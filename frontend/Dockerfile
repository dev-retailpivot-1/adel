FROM node:20-slim

WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .

# Construir la app para producción antes de arrancar el servidor.
RUN npm run build

EXPOSE 3000

CMD ["npm", "run", "start"]
