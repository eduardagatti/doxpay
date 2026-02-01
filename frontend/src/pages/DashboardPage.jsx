import React, { useState, useEffect } from 'react';
import { useAuth } from '../App';
import { toast } from 'sonner';
import { Wallet, LogOut, Plus, RefreshCcw, Copy, Loader2 } from 'lucide-react';

export default function DashboardPage() {
  const { user, logout, api } = useAuth();
  const [stats, setStats] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [amount, setAmount] = useState('');
  const [method, setMethod] = useState('pix');

  // Função movida para dentro do useEffect para parar o aviso do React
  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsRes, txnsRes] = await Promise.all([
        api.get('/api/dashboard/stats'),
        api.get('/v1/payments')
      ]);
      setStats(statsRes.data);
      setTransactions(txnsRes.data);
    } catch (error) {
      console.error("Erro ao buscar dados:", error);
      toast.error("Erro ao atualizar dados.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreatePayment = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post('/v1/payments', {
        method,
        amount: parseFloat(amount),
        description: "Venda via Dashboard"
      });
      toast.success(method === 'pix' ? 'Pix Gerado!' : 'Cobrança Gerada!');
      if (res.data.copy_paste) {
        navigator.clipboard.writeText(res.data.copy_paste);
        toast.info("Código Pix copiado!");
      }
      setShowModal(false);
      fetchData();
    } catch (error) { 
      console.error(error);
      toast.error('Erro ao criar pagamento'); 
    }
  };

  const formatMoney = (val) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(val);

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b h-16 flex items-center justify-between px-6 shadow-sm sticky top-0 z-10">
        <div className="font-bold text-xl flex items-center gap-2 text-blue-600">DOXPAY</div>
        <div className="flex items-center gap-4">
          <span className="text-sm font-medium text-gray-700">{user?.full_name}</span>
          <button onClick={logout} className="p-2 hover:bg-gray-100 rounded-full text-red-500">
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </header>

      <main className="p-6 max-w-6xl mx-auto space-y-6">
        {/* Mostra um Loading bonito enquanto carrega */}
        {loading && !stats ? (
          <div className="flex justify-center p-10"><Loader2 className="animate-spin text-blue-600" /></div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-white p-6 rounded-xl border shadow-sm">
                <div className="flex justify-between">
                  <div>
                    <p className="text-sm text-gray-500">Saldo Disponível</p>
                    <h3 className="text-2xl font-bold mt-1 text-green-600">{stats ? formatMoney(stats.available_balance) : '...'}</h3>
                  </div>
                  <Wallet className="h-8 w-8 text-gray-200" />
                </div>
              </div>
              
              <div className="bg-white p-6 rounded-xl border shadow-sm flex items-center justify-center">
                 <button onClick={() => setShowModal(true)} className="bg-blue-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-blue-700 flex items-center gap-2 w-full justify-center">
                   <Plus className="h-5 w-5" /> Nova Cobrança
                 </button>
              </div>
            </div>

            <div className="bg-white rounded-xl border shadow-sm overflow-hidden">
              <div className="p-4 border-b flex justify-between items-center bg-gray-50">
                <h3 className="font-semibold text-gray-700">Transações Recentes</h3>
                <button onClick={fetchData} className="p-2 hover:bg-gray-200 rounded-md"><RefreshCcw className="h-4 w-4"/></button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm text-left">
                  <thead className="bg-gray-100 text-gray-600">
                    <tr>
                      <th className="p-3">Método</th>
                      <th className="p-3">Valor</th>
                      <th className="p-3">Líquido</th>
                      <th className="p-3">Status</th>
                      <th className="p-3">Ação</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {transactions.map((txn) => (
                      <tr key={txn.id} className="hover:bg-gray-50">
                        <td className="p-3 uppercase font-bold text-gray-500">{txn.method}</td>
                        <td className="p-3 font-medium">{formatMoney(txn.gross_amount / 100)}</td>
                        <td className="p-3 text-green-600">{formatMoney(txn.net_amount / 100)}</td>
                        <td className="p-3">
                          <span className={`px-2 py-1 rounded-full text-xs font-bold ${txn.status === 'completed' ? 'bg-green-100 text-green-700' : 'bg-yellow-100 text-yellow-700'}`}>
                            {txn.status === 'completed' ? 'Pago' : 'Pendente'}
                          </span>
                        </td>
                        <td className="p-3">
                           {txn.copy_paste && (
                             <button onClick={() => {navigator.clipboard.writeText(txn.copy_paste); toast.success('Copiado!');}} className="text-blue-600 hover:underline flex items-center gap-1">
                               <Copy className="h-3 w-3" /> Copiar Pix
                             </button>
                           )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {transactions.length === 0 && <div className="p-8 text-center text-gray-400">Nenhuma venda ainda.</div>}
              </div>
            </div>
          </>
        )}
      </main>

      {showModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-sm space-y-4 shadow-xl">
            <h3 className="text-lg font-bold text-gray-900">Criar Nova Cobrança</h3>
            <div>
              <label className="block text-sm mb-1 font-medium">Valor (R$)</label>
              <input type="number" value={amount} onChange={e => setAmount(e.target.value)} className="w-full border rounded-md p-2 outline-none focus:ring-2 focus:ring-blue-500" placeholder="0.00" />
            </div>
            <div>
              <label className="block text-sm mb-1 font-medium">Método</label>
              <select value={method} onChange={e => setMethod(e.target.value)} className="w-full border rounded-md p-2 outline-none focus:ring-2 focus:ring-blue-500">
                <option value="pix">Pix</option>
                <option value="boleto">Boleto</option>
              </select>
            </div>
            <div className="flex gap-2 justify-end mt-4">
              <button onClick={() => setShowModal(false)} className="px-4 py-2 hover:bg-gray-100 rounded-md text-gray-600">Cancelar</button>
              <button onClick={handleCreatePayment} className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700">Gerar</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}