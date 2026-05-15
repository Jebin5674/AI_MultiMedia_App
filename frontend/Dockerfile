# Use the same Node image that is already working
FROM node:20-slim

WORKDIR /app

# Install dependencies
COPY package*.json ./
RUN npm install

# Copy source and build
COPY . .
RUN npm run build

# Install a simple web server
RUN npm install -g serve

# Expose the port
EXPOSE 5173

# Run the app using 'serve'
CMD ["serve", "-s", "dist", "-l", "5173"]