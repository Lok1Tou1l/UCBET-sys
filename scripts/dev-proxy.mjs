import http from 'node:http';
import net from 'node:net';

const port = Number(process.env.PROJECT_PORT ?? 8080);
const targets = {
  portal: Number(process.env.PORTAL_PORT ?? 3000),
  staff: Number(process.env.STAFF_PORT ?? 5173),
  api: Number(process.env.API_PORT ?? 8000),
};

function targetForPath(pathname) {
  if (
    pathname === '/api' ||
    pathname.startsWith('/api/') ||
    pathname === '/docs' ||
    pathname.startsWith('/docs/') ||
    pathname === '/redoc' ||
    pathname === '/openapi.json' ||
    pathname === '/health'
  ) {
    return targets.api;
  }
  if (pathname === '/staff' || pathname.startsWith('/staff/')) {
    return targets.staff;
  }
  return targets.portal;
}

function redirectStaffRoot(response) {
  response.writeHead(308, { Location: '/staff/' });
  response.end();
}

const server = http.createServer((request, response) => {
  const pathname = new URL(request.url, 'http://localhost').pathname;
  if (pathname === '/staff') {
    redirectStaffRoot(response);
    return;
  }

  const targetPort = targetForPath(pathname);
  const upstream = http.request(
    {
      host: '127.0.0.1',
      port: targetPort,
      method: request.method,
      path: request.url,
      headers: {
        ...request.headers,
        host: `127.0.0.1:${targetPort}`,
        'x-forwarded-host': request.headers.host ?? `127.0.0.1:${port}`,
        'x-forwarded-proto': 'http',
      },
    },
    (upstreamResponse) => {
      response.writeHead(upstreamResponse.statusCode ?? 502, upstreamResponse.headers);
      upstreamResponse.pipe(response);
    },
  );

  upstream.on('error', (error) => {
    if (response.headersSent) {
      response.destroy(error);
      return;
    }
    response.writeHead(502, { 'Content-Type': 'text/plain; charset=utf-8' });
    response.end(`Upstream service on port ${targetPort} is unavailable.`);
  });
  request.pipe(upstream);
});

server.on('upgrade', (request, clientSocket, head) => {
  const pathname = new URL(request.url, 'http://localhost').pathname;
  const targetPort = targetForPath(pathname);
  const upstreamSocket = net.connect(targetPort, '127.0.0.1');

  upstreamSocket.on('connect', () => {
    const headers = [];
    for (let index = 0; index < request.rawHeaders.length; index += 2) {
      const name = request.rawHeaders[index];
      const value = request.rawHeaders[index + 1];
      headers.push(
        `${name}: ${name.toLowerCase() === 'host' ? `127.0.0.1:${targetPort}` : value}`,
      );
    }
    upstreamSocket.write(
      `${request.method} ${request.url} HTTP/${request.httpVersion}\r\n${headers.join('\r\n')}\r\n\r\n`,
    );
    if (head.length > 0) upstreamSocket.write(head);
    upstreamSocket.pipe(clientSocket);
    clientSocket.pipe(upstreamSocket);
  });

  upstreamSocket.on('error', () => clientSocket.destroy());
  clientSocket.on('error', () => upstreamSocket.destroy());
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Project entry point: http://127.0.0.1:${port}`);
  console.log(`Portal :${targets.portal} | Staff :${targets.staff} | API :${targets.api}`);
});
