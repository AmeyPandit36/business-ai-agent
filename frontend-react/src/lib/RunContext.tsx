import React, { createContext, useContext, useState, useEffect } from 'react';
import { supabase } from './supabase';

export interface RunRecord {
  id: string;
  filename: string;
  created_at: string;
  workflow_status: string;
  business_health_score: number | null;
  quality_score: number | null;
  critic_approval: string | null;
  elapsed_seconds: number | null;
  errors: string[];
  analytics_report?: Record<string, any> | null;
  executive_report?: Record<string, any> | null;
  critic_report?: Record<string, any> | null;
  validation_report?: Record<string, any> | null;
  cleaning_report?: Record<string, any> | null;
}

interface RunContextType {
  selectedRun: RunRecord | null;
  previousRun: RunRecord | null;
  runsList: RunRecord[];
  loading: boolean;
  error: string | null;
  selectRun: (id: string) => Promise<void>;
  refreshRuns: () => Promise<void>;
}

const RunContext = createContext<RunContextType | undefined>(undefined);

export const RunProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [selectedRun, setSelectedRun] = useState<RunRecord | null>(null);
  const [previousRun, setPreviousRun] = useState<RunRecord | null>(null);
  const [runsList, setRunsList] = useState<RunRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchRuns = async (runIdToSelect?: string) => {
    try {
      setLoading(true);
      setError(null);

      // Fetch the last 50 runs sorted by created_at DESC
      const { data, error: err } = await supabase
        .from('runs')
        .select('*')
        .order('created_at', { ascending: false })
        .limit(50);

      if (err) throw err;

      const runs = (data || []) as RunRecord[];
      setRunsList(runs);

      if (runs.length > 0) {
        // Find the run to select: either the specified one, or the latest successful run, or the latest run
        let activeRun: RunRecord | null = null;
        
        if (runIdToSelect) {
          activeRun = runs.find((r) => r.id === runIdToSelect) || null;
        }

        if (!activeRun) {
          // Default to the latest successful run
          activeRun = runs.find((r) => r.workflow_status === 'success') || runs[0];
        }

        setSelectedRun(activeRun);

        // Find the previous successful run (the one immediately older than the activeRun)
        if (activeRun) {
          const activeIndex = runs.findIndex((r) => r.id === activeRun.id);
          // Search older runs in the list that have status 'success'
          const prev = runs.slice(activeIndex + 1).find((r) => r.workflow_status === 'success');
          setPreviousRun(prev || null);
        } else {
          setPreviousRun(null);
        }
      } else {
        setSelectedRun(null);
        setPreviousRun(null);
      }
    } catch (e) {
      console.error('Error fetching runs:', e);
      setError(e instanceof Error ? e.message : 'Failed to load runs.');
    } finally {
      setLoading(false);
    }
  };

  const selectRun = async (id: string) => {
    // If the run is already loaded in the list, select it and find its previous run
    const run = runsList.find((r) => r.id === id);
    if (run) {
      setSelectedRun(run);
      const activeIndex = runsList.findIndex((r) => r.id === id);
      const prev = runsList.slice(activeIndex + 1).find((r) => r.workflow_status === 'success');
      setPreviousRun(prev || null);
    } else {
      // Fetch it directly if not in current list
      try {
        setLoading(true);
        const { data, error: err } = await supabase
          .from('runs')
          .select('*')
          .eq('id', id)
          .single();
        if (err) throw err;
        const newRun = data as RunRecord;
        setSelectedRun(newRun);
        
        // Refresh list to pull updated elements
        await fetchRuns(id);
      } catch (e) {
        setError(e instanceof Error ? e.message : 'Failed to load run details.');
        setLoading(false);
      }
    }
  };

  useEffect(() => {
    fetchRuns();

    // Subscribe to realtime updates for the runs table
    const channel = supabase
      .channel('runs-context-tracker')
      .on(
        'postgres_changes',
        { event: '*', schema: 'public', table: 'runs' },
        () => {
          fetchRuns(selectedRun?.id);
        }
      )
      .subscribe();

    return () => {
      supabase.removeChannel(channel);
    };
  }, []);

  return (
    <RunContext.Provider
      value={{
        selectedRun,
        previousRun,
        runsList,
        loading,
        error,
        selectRun,
        refreshRuns: fetchRuns,
      }}
    >
      {children}
    </RunContext.Provider>
  );
};

export const useRun = () => {
  const context = useContext(RunContext);
  if (context === undefined) {
    throw new Error('useRun must be used within a RunProvider');
  }
  return context;
};
