// Basic Login/Signup API using Express.js (no tokens, no custom middleware)

const express = require('express');
const crypto = require('crypto'); // for generating random tokens
const app = express();
const PORT = process.env.PORT || 3000;

// Use built‑in JSON body parser
app.use(express.json());

// In‑memory store for users (for demo purposes only)
// Structure: { username: { password: 'plainTextPassword' } }
const users = {};

// In‑memory store for tokens: { token: username }
const tokens = {};

// Middleware to protect routes using token authentication
function authMiddleware(req, res, next) {
  const authHeader = req.headers['authorization'];
  if (!authHeader) {
    return res.status(401).json({ message: 'Missing Authorization header.' });
  }
  const parts = authHeader.split(' ');
  if (parts.length !== 2 || parts[0] !== 'Bearer') {
    return res.status(401).json({ message: 'Invalid Authorization format. Use Bearer <token>.' });
  }
  const token = parts[1];
  const username = tokens[token];
  if (!username) {
    return res.status(401).json({ message: 'Invalid or expired token.' });
  }
  // Attach user info to request for downstream handlers
  req.user = { username };
  next();
}

// Helper to generate a random token string
function generateToken() {
  return crypto.randomBytes(16).toString('hex');
}

// Signup route
app.post('/signup', (req, res) => {
  const { username, password } = req.body;
  if (!username || !password) {
    return res.status(400).json({ message: 'Username and password are required.' });
  }
  if (users[username]) {
    return res.status(409).json({ message: 'User already exists.' });
  }
  // Store user (password stored in plain text for simplicity – NOT for production)
  users[username] = { password };
  return res.status(201).json({ message: 'User created successfully.' });
});

// Login route
app.post('/login', (req, res) => {
  const { username, password } = req.body;
  if (!username || !password) {
    return res.status(400).json({ message: 'Username and password are required.' });
  }
  const user = users[username];
  if (!user || user.password !== password) {
    return res.status(401).json({ message: 'Invalid credentials.' });
  }
  // Generate a random token and store it
  const token = generateToken();
  tokens[token] = username;
  // Return token to client
  return res.status(200).json({ message: 'Login successful.', token });
});

// Example protected route
app.get('/protected', authMiddleware, (req, res) => {
  res.json({ message: `Hello, ${req.user.username}! You have accessed a protected route.` });
});

// Simple health check endpoint
app.get('/', (req, res) => {
  res.send('Express server is running.');
});

app.listen(PORT, () => {
  console.log(`Server listening on port ${PORT}`);
});
