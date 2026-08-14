// Direct-Mongo test helper, mirroring backend/tests/conftest.py's
// _mark_verified(): there is no API endpoint to mark an email verified
// (by design — real verification requires clicking a real emailed link),
// so E2E registration flows verify the same way the backend suite does.
const { MongoClient } = require('mongodb');

const MONGO_URL = process.env.MONGO_URL || 'mongodb://localhost:27017';
const DB_NAME = process.env.DB_NAME || 'pixelgarage_dev';

async function markEmailVerified(email) {
  const client = new MongoClient(MONGO_URL);
  try {
    await client.connect();
    await client.db(DB_NAME).collection('users').updateOne(
      { email },
      { $set: { email_verified: true } },
    );
  } finally {
    await client.close();
  }
}

// Same rationale as markEmailVerified — no UI/API path to grant admin, so
// admin-panel specs promote the same way backend/tests/conftest.py-adjacent
// admin fixtures do (direct Mongo write).
async function promoteToAdmin(email) {
  const client = new MongoClient(MONGO_URL);
  try {
    await client.connect();
    await client.db(DB_NAME).collection('users').updateOne(
      { email },
      { $set: { is_admin: true } },
    );
  } finally {
    await client.close();
  }
}

module.exports = { markEmailVerified, promoteToAdmin };
