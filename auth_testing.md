Auth-Gated App Testing Playbook (unified session-token auth: email/password + Emergent Google)

Cookie name: session_token (httpOnly, secure, samesite=none). Also accepted as Authorization: Bearer <token>.

Step 1: Email/password
curl -c cookies.txt -X POST {BASE}/api/auth/login -H "Content-Type: application/json" -d '{"email":"demo@pixelgarage.app","password":"Demo1234!"}'
curl -b cookies.txt {BASE}/api/auth/me
Register: POST /api/auth/register {name,email,password}

Step 2: Protected endpoints (need session cookie or Bearer)
GET /api/garage, GET /api/profile, POST /api/recognize {image_base64}, DELETE /api/garage/{id}, GET /api/badges

Step 3: Create a test session directly in Mongo (for browser tests)
mongosh --eval "
use('test_database');
var uid='test-user-'+Date.now();
var tok='test_session_'+Date.now();
db.users.insertOne({user_id:uid,email:'t'+Date.now()+'@ex.com',name:'Test',picture:null,password_hash:null,auth_provider:'google',earned_badges:[],created_at:new Date().toISOString()});
db.user_sessions.insertOne({user_id:uid,session_token:tok,expires_at:new Date(Date.now()+7*24*3600*1000).toISOString(),created_at:new Date().toISOString()});
print('token '+tok);"
Then set cookie session_token=<tok> (secure, sameSite=None) and navigate to {BASE}/scan.

Notes:
- All user queries exclude _id and use user_id.
- recognize returns {record, new_badges}. garage/profile are user-scoped.
- Sprite gen takes 15-30s; use timeout>=180s.
