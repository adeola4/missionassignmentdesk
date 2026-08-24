export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

async function getGoogleCreds() {
  const fs = await import('fs');
  const path = await import('path');
  const { Credentials } = await import('google-auth-library');
  const tok = JSON.parse(fs.readFileSync(path.join(process.env.HOME || '/home/ubuntu', '.hermes', 'google_token.json'), 'utf8'));
  const creds = new Credentials({
    refresh_token: tok.refresh_token,
    client_email: tok.client_email,
    client_id: tok.client_id,
    client_secret: tok.client_secret,
    type: 'authorized_user',
    token_uri: tok.token_uri,
  });
  return creds;
}

export async function POST(request) {
  try {
    const payload = await request.json();
    const { role, meta, title } = payload || {};
    if (!role || !meta) {
      return new Response(JSON.stringify({ error: 'Missing required fields: role, meta' }), { status: 400, headers: { 'Content-Type': 'application/json' } });
    }

    const creds = await getGoogleCreds();
    const google = (await import('googleapis')).google;
    const drive = google.drive({ version: 'v3', auth: creds });
    const MediaFileUpload = (await import('googleapis')).google.drive.MediaFileUpload;

    const fs = await import('fs');
    const os = await import('os');
    const path = await import('path');
    const tmp = path.join(os.tmpdir(), `mission-${Date.now()}.txt`);
    fs.writeFileSync(tmp, meta, 'utf8');

    const media = new MediaFileUpload(tmp, { mimeType: 'text/plain' });
    const upload = await drive.files.create({ body: { name: title || 'Mission Draft', parents: ['root'] }, media_body: media, fields: 'id' });
    const txtId = upload.data.id;

    const copied = await drive.files.copy({ fileId: txtId, requestBody: { name: title || 'Mission Draft', mimeType: 'application/vnd.google-apps.document' } });
    const docId = copied.data.id;

    await drive.files.delete({ fileId: txtId });
    await drive.permissions.create({ fileId: docId, requestBody: { role: 'reader', type: 'anyone' } });

    const docLink = `https://docs.google.com/document/d/${docId}/edit?usp=sharing`;

    return new Response(JSON.stringify({ ok: true, role, docId, link: docLink, meta }), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    });
  } catch (err) {
    return new Response(JSON.stringify({ error: err.message || String(err) }), { status: 500, headers: { 'Content-Type': 'application/json' } });
  }
}
