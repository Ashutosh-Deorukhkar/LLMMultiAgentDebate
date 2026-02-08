# Configuration Directory

This directory contains configuration files for the project.

## Files

### api_keys.json (gitignored)
API keys for LLM providers. This file is automatically created when you configure keys through the UI.

**Never commit this file to version control!**

Example structure:
```json
{
  "openai": "sk-...",
  "anthropic": "sk-ant-...",
  "google": "..."
}
```

## Security Best Practices

1. **Never share API keys**: Keys in this directory are gitignored
2. **Rotate keys regularly**: Update keys periodically for security
3. **Use read-only keys**: If possible, use API keys with minimal permissions
4. **Monitor usage**: Check your provider dashboards for unexpected usage

## Environment Variables (Alternative)

You can also set API keys via environment variables:

```bash
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
export GOOGLE_API_KEY="..."
```
