import React, { useState } from 'react';
import { useAuth } from '../App';
import { toast } from 'sonner';
import { Lock, Mail, User, ArrowRight, Loader2 } from 'lucide-react';

export default function LoginPage() {
  const { login, api } = useAuth();
  const [isLogin, setIsLogin] = useState(true);
  const [loading, setLoading] = useState(false);
  
  const [formData, setFormData] = useState({
    email: '',
    password: '',
    full_name: ''
  });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (isLogin) {
        const res = await api.post('/api/auth/login', {
          email: formData.email,
          password: formData.password
        });
        login(res.data.access_token, res.data.user);
        toast.success('Bem-vindo de volta!');
      } else {
        const res = await api.post('/api/auth/register', formData);
        login(res.data.access_token, res.data.user);
        toast.success('Conta criada com sucesso!');
      }
    } catch (error) {
      const msg = error.response?.data?.detail || "Erro ao conectar";
      toast.error(typeof msg === 'string' ? msg : "Erro nos dados");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 p-4">
      <div className="w-full max-w-md bg-white rounded-xl shadow-lg border p-8 space-y-6">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-gray-900">DOXPAY</h1>
          <p className="text-sm text-gray-500">{isLogin ? 'Entre na sua conta' : 'Crie sua conta grátis'}</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {!isLogin && (
            <div className="relative">
              <User className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
              <input
                required type="text" placeholder="Nome Completo"
                className="w-full pl-10 h-10 border rounded-md focus:ring-2 focus:ring-blue-500 outline-none"
                value={formData.full_name}
                onChange={e => setFormData({...formData, full_name: e.target.value})}
              />
            </div>
          )}
          <div className="relative">
            <Mail className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
            <input
              required type="email" placeholder="seu@email.com"
              className="w-full pl-10 h-10 border rounded-md focus:ring-2 focus:ring-blue-500 outline-none"
              value={formData.email}
              onChange={e => setFormData({...formData, email: e.target.value})}
            />
          </div>
          <div className="relative">
            <Lock className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
            <input
              required type="password" placeholder="Senha"
              className="w-full pl-10 h-10 border rounded-md focus:ring-2 focus:ring-blue-500 outline-none"
              value={formData.password}
              onChange={e => setFormData({...formData, password: e.target.value})}
            />
          </div>

          <button disabled={loading} className="w-full h-10 bg-blue-600 text-white rounded-md hover:bg-blue-700 flex items-center justify-center font-medium">
            {loading ? <Loader2 className="animate-spin h-4 w-4" /> : (
              <>{isLogin ? 'Entrar' : 'Criar Conta'} <ArrowRight className="ml-2 h-4 w-4" /></>
            )}
          </button>
        </form>

        <div className="text-center">
          <button onClick={() => setIsLogin(!isLogin)} className="text-sm text-blue-600 hover:underline">
            {isLogin ? "Não tem conta? Cadastre-se" : "Já tem conta? Entrar"}
          </button>
        </div>
      </div>
    </div>
  );
}