let input = '';
for await (const chunk of process.stdin) input += chunk;
const {credentials, origin, action} = JSON.parse(input);
let cookie = '';
async function call(method, route, body) {
  const response = await fetch('http://127.0.0.1:3000' + route, {
    method, headers: {'Origin': origin, 'Content-Type': 'application/json', ...(cookie ? {Cookie: cookie} : {})},
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(10000)
  });
  if (response.headers.getSetCookie().length)
    cookie = response.headers.getSetCookie().map(x => x.split(';')[0]).join('; ');
  return {status: response.status, body: await response.json().catch(() => ({}))};
}
try {
  let login = await call('POST', '/api/auth/sign-in/email', credentials);
  let created = false;
  if (login.status === 401 && action === 'initialize') {
    const signup = await call('POST', '/api/auth/sign-up/email', credentials);
    if (signup.status !== 200) throw new Error('Signup failed: HTTP ' + signup.status);
    created = true;
    login = await call('POST', '/api/auth/sign-in/email', credentials);
  }
  if (login.status !== 200) throw new Error('Login failed: HTTP ' + login.status);
  const me = await call('GET', '/api/v1/users/me');
  const session = await call('GET', '/api/auth/get-session');
  if (me.status !== 200 || session.body.user?.role !== 'admin' || me.body.email !== credentials.email)
    throw new Error('Expected initial administrator not confirmed');
  if (action === 'verify-closed') {
    const denied = await call('POST', '/api/auth/sign-up/email', {...credentials, email: 'blocked-lite@example.invalid'});
    if (denied.status !== 403) throw new Error('Registration closure not confirmed: HTTP ' + denied.status);
  }
  console.log(JSON.stringify({created, admin: true, registration_closed: action === 'verify-closed'}));
} catch (error) {
  console.error(error.message);
  process.exit(1);
}
