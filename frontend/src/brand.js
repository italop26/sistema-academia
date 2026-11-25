// Personalização por instalação; nunca coloque credenciais em variáveis VITE_*.
export const brand = {
  name: import.meta.env.VITE_BRAND_NAME || 'Academia / Pilates',
  tagline: import.meta.env.VITE_BRAND_TAGLINE || 'Mais cuidado. Mais movimento.',
  demo: import.meta.env.VITE_DEMO_MODE === 'true',
};
