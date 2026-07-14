import { useState } from 'react';
import { Download, Printer, Copy, Check } from 'lucide-react';
import { supabase } from '../../lib/supabase';

interface ReaderFooterProps {
  filename: string;
  summaryText: string;
}

export default function ReaderFooter({ filename, summaryText }: ReaderFooterProps) {
  const [copied, setCopied] = useState(false);

  const handleDownload = async () => {
    try {
      const { data, error: err } = await supabase.storage
        .from('reports')
        .createSignedUrl(filename, 3600);

      if (err || !data?.signedUrl) {
        alert('Failed to generate download link. Please try again.');
        return;
      }

      window.open(data.signedUrl, '_blank');
    } catch (e) {
      console.error(e);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(summaryText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-3)', justifyContent: 'center', marginTop: 'var(--space-8)' }}>
      <button className="btn btn-primary" onClick={handleDownload}>
        <Download size={16} /> Download Official PDF Report
      </button>

      <button className="btn btn-secondary" onClick={handlePrint}>
        <Printer size={16} /> Print Report
      </button>

      <button className="btn btn-secondary" onClick={handleCopy} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        {copied ? <Check size={16} style={{ color: 'var(--success)' }} /> : <Copy size={16} />}
        {copied ? 'Copied Summary!' : 'Copy Briefing Summary'}
      </button>
    </div>
  );
}
