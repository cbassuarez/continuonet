// Same request/response contract as the site's Pyodide worker, for subprocess checkpoints.
self.onmessage = async ({ data }) => {
  try {
    const response = await fetch('NATIVE_ENDPOINT', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
    });
    if (!response.ok) throw new Error(`Native player returned ${response.status}. Reload this checkpoint.`);
    postMessage({ id: data.id, result: await response.json() });
  } catch (error) {
    postMessage({ id: data.id, result: { error: String(error) } });
  }
};
postMessage({ ready: true });
