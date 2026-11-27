import { spawn, spawnSync, ChildProcess } from 'child_process';
import fs from 'fs';
import os from 'os';
import path from 'path';
import express from 'express';
import { createProxyMiddleware } from 'http-proxy-middleware';

const PORT = Number(process.env.PORT || 3000);
// Port 8000 is reserved by the container control-plane-api; run FastAPI on 8001 internally.
const FASTAPI_PORT = Number(process.env.FASTAPI_PORT || 8001);
const BACKEND_DIR = path.resolve(process.cwd(), 'adosx-reconciliation', 'backend');
const VENV_DIR = path.join(BACKEND_DIR, '.venv');
const IS_WINDOWS = os.platform() === 'win32';
const VENV_PYTHON = IS_WINDOWS
  ? path.join(VENV_DIR, 'Scripts', 'python.exe')
  : path.join(VENV_DIR, 'bin', 'python');
const PYTHON_CANDIDATES = IS_WINDOWS ? ['python', 'py', 'python3'] : ['python3', 'python'];

function hasFastApiInstalled(pythonBin: string): boolean {
  const res = spawnSync(pythonBin, ['-c', 'import fastapi, uvicorn, sqlalchemy, pydantic, multipart'], {
    cwd: BACKEND_DIR,
    stdio: 'ignore',
  });
  return res.status === 0;
}

function commandExists(command: string): boolean {
  const res = spawnSync(command, ['--version'], { stdio: 'ignore' });
  return res.status === 0;
}

function resolveSystemPython(): string {
  for (const candidate of PYTHON_CANDIDATES) {
    if (commandExists(candidate)) {
      return candidate;
    }
  }
  throw new Error(
    `Python was not found. Install Python 3.11+ and ensure one of ${PYTHON_CANDIDATES.join(', ')} is on PATH.`
  );
}

function ensurePythonEnvironment(): string {
  if (fs.existsSync(VENV_PYTHON) && hasFastApiInstalled(VENV_PYTHON)) {
    return VENV_PYTHON;
  }

  for (const candidate of PYTHON_CANDIDATES) {
    if (hasFastApiInstalled(candidate)) {
      return candidate;
    }
  }

  const systemPython = resolveSystemPython();
  console.log('Bootstrapping Python virtual environment for FastAPI backend...');
  if (!fs.existsSync(VENV_PYTHON)) {
    const venvArgs = IS_WINDOWS
      ? ['-m', 'venv', VENV_DIR]
      : ['-m', 'venv', '--without-pip', VENV_DIR];
    const venvRes = spawnSync(systemPython, venvArgs, {
      cwd: BACKEND_DIR,
      stdio: 'inherit',
    });
    if (venvRes.status !== 0) {
      throw new Error('Failed to create Python virtual environment.');
    }
  }

  if (IS_WINDOWS) {
    const reqPath = path.join(BACKEND_DIR, 'requirements.txt');
    const pipInstallRes = spawnSync(VENV_PYTHON, ['-m', 'pip', 'install', '--no-cache-dir', '-r', reqPath], {
      cwd: BACKEND_DIR,
      stdio: 'inherit',
    });
    if (pipInstallRes.status !== 0) {
      throw new Error('Failed to install Python requirements.');
    }
    return VENV_PYTHON;
  }

  const pipCheck = spawnSync(VENV_PYTHON, ['-m', 'pip', '--version'], { stdio: 'ignore' });
  if (pipCheck.status !== 0) {
    const getPipPath = '/tmp/get-pip.py';
    const dlRes = spawnSync('curl', ['-sSL', 'https://bootstrap.pypa.io/get-pip.py', '-o', getPipPath], {
      stdio: 'inherit',
    });
    if (dlRes.status !== 0) {
      throw new Error('Failed to download get-pip.py.');
    }
    const installPipRes = spawnSync(VENV_PYTHON, [getPipPath], {
      cwd: BACKEND_DIR,
      stdio: 'inherit',
    });
    if (fs.existsSync(getPipPath)) {
      fs.unlinkSync(getPipPath);
    }
    if (installPipRes.status !== 0) {
      throw new Error('Failed to install pip into virtual environment.');
    }
  }

  const reqPath = path.join(BACKEND_DIR, 'requirements.txt');
  const pipInstallRes = spawnSync(VENV_PYTHON, ['-m', 'pip', 'install', '--no-cache-dir', '-r', reqPath], {
    cwd: BACKEND_DIR,
    stdio: 'inherit',
  });
  if (pipInstallRes.status !== 0) {
    throw new Error('Failed to install Python requirements.');
  }

  return VENV_PYTHON;
}

function startFastApiBackend(pythonBin: string): ChildProcess {
  const proc = spawn(
    pythonBin,
    ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', String(FASTAPI_PORT)],
    {
      cwd: BACKEND_DIR,
      stdio: 'inherit',
      env: {
        ...process.env,
        PYTHONUNBUFFERED: '1',
      },
    }
  );

  proc.on('exit', (code, signal) => {
    if (signal !== 'SIGTERM' && signal !== 'SIGINT') {
      console.error(`FastAPI backend exited unexpectedly (code=${code}, signal=${signal})`);
    }
  });

  return proc;
}

async function waitForBackendReady(timeoutMs = 15000): Promise<void> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(`http://127.0.0.1:${FASTAPI_PORT}/api/health`);
      if (res.ok) {
        return;
      }
    } catch {
      // Backend still starting
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  console.warn('FastAPI backend did not respond within startup timeout; proxy will continue retrying on requests.');
}

async function startServer() {
  const pythonBin = ensurePythonEnvironment();
  const backendProc = startFastApiBackend(pythonBin);

  const cleanup = () => {
    if (!backendProc.killed) {
      backendProc.kill('SIGTERM');
    }
    process.exit(0);
  };

  process.on('SIGINT', cleanup);
  process.on('SIGTERM', cleanup);

  await waitForBackendReady();

  const app = express();

  app.use(
    createProxyMiddleware({
      target: `http://127.0.0.1:${FASTAPI_PORT}`,
      changeOrigin: true,
      pathFilter: '/api',
    })
  );

  const isProd = process.env.NODE_ENV === 'production';
  const distDir = path.resolve(process.cwd(), 'dist');

  if (!isProd || !fs.existsSync(distDir)) {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      configFile: path.resolve(process.cwd(), 'vite.config.ts'),
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Server listening on http://0.0.0.0:${PORT} (proxying /api -> FastAPI :${FASTAPI_PORT})`);
  });
}

startServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
