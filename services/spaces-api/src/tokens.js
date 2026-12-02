const jwt = require('jsonwebtoken');

const ISSUER = 'garighor-users-api';

function verifyToken(token, secret) {
  return jwt.verify(token, secret, { algorithms: ['HS256'], issuer: ISSUER });
}

function requireRole(secret, ...roles) {
  return (req, res, next) => {
    const [scheme, token] = (req.get('authorization') || '').split(' ');
    if (scheme !== 'Bearer' || !token) {
      return res.status(401).json({ error: 'missing token' });
    }
    let claims;
    try {
      claims = verifyToken(token, secret);
    } catch {
      return res.status(401).json({ error: 'invalid token' });
    }
    if (roles.length > 0 && !roles.includes(claims.role)) {
      return res.status(403).json({ error: 'forbidden' });
    }
    req.user = { id: Number(claims.sub), username: claims.username, role: claims.role };
    return next();
  };
}

module.exports = { verifyToken, requireRole, ISSUER };