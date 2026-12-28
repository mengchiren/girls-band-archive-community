import { cpSync } from 'node:fs'
cpSync('dist/assets', 'assets', { recursive: true })
cpSync('dist/index.html', 'index.html')
