/**
 * useBackendStatus — polls all backend connection endpoints once on mount.
 * Returns live status for the API server and Ollama.
 */
import { useState, useEffect, useCallback } from 'react';
import { fetchHealth, fetchAiStatus, fetchAiModels } from '../services/api';

export function useBackendStatus() {
  const [backendStatus, setBackendStatus] = useState({
    loading: true,
    online: false,
    message: '',
    error: null,
  });

  const [ollamaStatus, setOllamaStatus] = useState({
    loading: true,
    reachable: false,
    url: '',
    message: '',
    error: null,
  });

  const [modelsStatus, setModelsStatus] = useState({
    loading: true,
    available: false,
    models: [],
    count: 0,
    message: '',
    error: null,
  });

  const refresh = useCallback(async () => {
    // Reset to loading
    setBackendStatus((s) => ({ ...s, loading: true, error: null }));
    setOllamaStatus((s) => ({ ...s, loading: true, error: null }));
    setModelsStatus((s) => ({ ...s, loading: true, error: null }));

    const [healthResult, aiStatusResult, modelsResult] = await Promise.all([
      fetchHealth(),
      fetchAiStatus(),
      fetchAiModels(),
    ]);

    if (healthResult.error) {
      setBackendStatus({ loading: false, online: false, message: '', error: healthResult.error });
    } else {
      setBackendStatus({
        loading: false,
        online: healthResult.data?.status === 'success',
        message: healthResult.data?.message || '',
        error: null,
      });
    }

    if (aiStatusResult.error) {
      setOllamaStatus({ loading: false, reachable: false, url: '', message: '', error: aiStatusResult.error });
    } else {
      const d = aiStatusResult.data?.data || {};
      setOllamaStatus({
        loading: false,
        reachable: d.reachable ?? false,
        url: d.url || '',
        message: d.message || '',
        error: null,
      });
    }

    if (modelsResult.error) {
      setModelsStatus({ loading: false, available: false, models: [], count: 0, message: '', error: modelsResult.error });
    } else {
      const d = modelsResult.data?.data || {};
      setModelsStatus({
        loading: false,
        available: d.available ?? false,
        models: d.models || [],
        count: d.count ?? 0,
        message: d.message || '',
        error: null,
      });
    }
  }, []);

  useEffect(() => {
    let ignore = false;
    async function init() {
      const [healthResult, aiStatusResult, modelsResult] = await Promise.all([
        fetchHealth(),
        fetchAiStatus(),
        fetchAiModels(),
      ]);
      if (ignore) return;

      if (healthResult.error) {
        setBackendStatus({ loading: false, online: false, message: '', error: healthResult.error });
      } else {
        setBackendStatus({
          loading: false,
          online: healthResult.data?.status === 'success',
          message: healthResult.data?.message || '',
          error: null,
        });
      }

      if (aiStatusResult.error) {
        setOllamaStatus({ loading: false, reachable: false, url: '', message: '', error: aiStatusResult.error });
      } else {
        const d = aiStatusResult.data?.data || {};
        setOllamaStatus({
          loading: false,
          reachable: d.reachable ?? false,
          url: d.url || '',
          message: d.message || '',
          error: null,
        });
      }

      if (modelsResult.error) {
        setModelsStatus({ loading: false, available: false, models: [], count: 0, message: '', error: modelsResult.error });
      } else {
        const d = modelsResult.data?.data || {};
        setModelsStatus({
          loading: false,
          available: d.available ?? false,
          models: d.models || [],
          count: d.count ?? 0,
          message: d.message || '',
          error: null,
        });
      }
    }

    init();
    return () => {
      ignore = true;
    };
  }, []);

  return { backendStatus, ollamaStatus, modelsStatus, refresh };
}
