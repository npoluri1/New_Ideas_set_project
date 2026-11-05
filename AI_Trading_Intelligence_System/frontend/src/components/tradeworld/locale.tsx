// AUTO-DOCUMENTATION: logical comments: frontend/src/components/tradeworld/locale.tsx
// Purpose: Lightweight i18n for the TradeWorld section — locale provider, RTL
// switching, and en/ar dictionaries (other locales fall back to English),
// mirroring the TradeWorld scaffold dictionaries.ts contract.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { createContext, useContext, useEffect, useState, ReactNode } from 'react';

export interface Dict {
  dir: 'ltr' | 'rtl';
  nav: Record<string, string>;
  hero: { badge: string; title: string; sub: string; cta: string };
  stats: { countries: string; topics: string; markets: string; safety: string };
  feat: { advisor: string; currency: string; education: string; security: string };
  countries: { title: string; sub: string; search: string; empty: string; col: Record<string, string> };
  portfolio: { title: string; sub: string; cash: string; equity: string; pnl: string; holdings: string; refresh: string; empty: string; total: string };
  trade: { title: string; sub: string; instrument: string; price: string; bid: string; ask: string; side: string; buy: string; sell: string; qty: string; type: string; market: string; limit: string; limitPrice: string; submit: string; result: string; fees: string; total: string; rejected: string };
  advisor: { title: string; sub: string; symbol: string; question: string; style: string; styles: Record<string, string>; ask: string; recommendation: string; thesis: string; bull: string; bear: string; metrics: string; sizing: string; risks: string; sources: string; confidence: string; refusal: string; demo: string };
  learn: { title: string; sub: string; lesson1: string; lesson2: string; glossary: string; quiz: string; quizHint: string; q: { q1: string; q2: string; q3: string; a1: string; a2: string; a3: string; oa: string; ob: string; oc: string }; correct: string; wrong: string };
  disclaimer: string;
  footer: { notice: string; research: string; risk: string };
  back: string;
  region: Record<string, string>;
}

const en: Dict = {
  dir: 'ltr',
  nav: { home: 'Home', countries: '196 Countries', portfolio: 'Portfolio', trade: 'Trade (Paper)', learn: 'Learn', advisor: 'AI Advisor' },
  hero: {
    badge: 'Education-first. Guardrails-first. Global.',
    title: 'Trade ideas, learn markets, and simulate in 196 countries.',
    sub: 'A paper-trading + education platform with an advisor-grade AI that explains every suggestion. Real execution only through licensed local brokers.',
    cta: 'Open paper trade desk',
  },
  stats: { countries: 'countries served', topics: 'learning topics', markets: 'global exchanges', safety: 'guardrail layers on AI' },
  feat: { advisor: 'Advisor-grade AI suggestions', currency: 'Multi-currency wallets & payouts', education: 'Trading Master Hub curriculum', security: 'KYC, AML & sanctions screening' },
  countries: {
    title: 'All 196 countries',
    sub: 'Regime config per country: languages, currency, payment rails, gating. Real-money execution only where a licensed broker partner is wired.',
    search: 'Filter country…',
    empty: 'No countries match your filter.',
    col: { name: 'Territory', code: 'ISO', languages: 'Languages', currency: 'Currency', region: 'Region', rails: 'Payment rails', mode: 'Mode', risk: 'Risk' },
  },
  portfolio: {
    title: 'Paper portfolio', sub: 'Simulated positions marked to demo market data. Not real money.',
    cash: 'Cash (USD)', equity: 'Equity (USD)', pnl: 'Unrealized P&L', holdings: 'Holdings', refresh: 'Refresh', empty: 'No holdings yet.', total: 'Total',
  },
  trade: {
    title: 'Paper trade desk',
    sub: 'Place simulated orders against demo quotes. Zero real money, but realistic slippage and fees.',
    instrument: 'Instrument', price: 'Price', bid: 'Bid', ask: 'Ask', side: 'Side', buy: 'Buy', sell: 'Sell',
    qty: 'Quantity', type: 'Order type', market: 'Market', limit: 'Limit', limitPrice: 'Limit price', submit: 'Place paper order',
    result: 'Paper fill', fees: 'Fees', total: 'Total', rejected: 'Rejected',
  },
  advisor: {
    title: 'AI Financial Advisor (demo)',
    sub: 'Emulates a broker research desk: thesis, bull/bear cases, metrics, sizing, risks and sources.',
    symbol: 'Asset', question: 'Your question (optional)', style: 'Risk style', styles: { conservative: 'Conservative', balanced: 'Balanced', growth: 'Growth' },
    ask: 'Generate advice card',
    recommendation: 'Recommendation', thesis: 'Thesis', bull: 'Bull case', bear: 'Bear case', metrics: 'Key metrics', sizing: 'Suggested sizing (educational)', risks: 'Risk notes', sources: 'Sources', confidence: 'Confidence', refusal: 'Refused', demo: 'Demo metadata',
  },
  learn: {
    title: 'Learn — Trading Master Hub',
    sub: 'Plain-English lessons with glue-free examples, inline glossary and a quiz.',
    lesson1: 'What is trading?',
    lesson2: 'ETFs in one purchase',
    glossary: 'Glossary', quiz: 'Quick quiz', quizHint: 'Answer all three to finish the lesson.',
    q: {
      q1: 'What is a "buy" order?',
      q2: 'What does an ETF hold?',
      q3: 'Why do exchanges use lot sizes?',
      a1: 'An instruction to purchase an asset at the current market price',
      a2: 'A basket of underlying securities',
      a3: 'To standardise trade sizes and liquidity',
      oa: 'A guaranteed profit', ob: 'A basket of underlying securities', oc: 'A share of a single company',
    },
    correct: 'Correct!', wrong: 'Not quite — review the lessons and try again.',
  },
  disclaimer: 'NOT FINANCIAL ADVICE — educational purposes only. Past performance does not guarantee future results.',
  footer: { notice: 'All prices and advice on this demo are simulated.', research: 'Demo advisor model — ungrounded mock. Production M6 uses RAG + guardrails.', risk: 'Trading involves risk. Consult a licensed advisor.' },
  back: 'Back to main dashboard',
  region: { apac: 'Asia-Pacific', emea: 'Europe & Middle East', africa: 'Africa', mena: 'MENA', americas: 'Americas' },
};

const ar: Dict = {
  dir: 'rtl',
  nav: { home: 'الرئيسية', countries: 'دول العالم', portfolio: 'المحفظة', trade: 'تداول تجريبي', learn: 'تعلّم', advisor: 'المستشار الذكي' },
  hero: {
    badge: 'التعليم أولاً. الحماية أولاً. عالمي.',
    title: 'تداول، تعلّم، وحاكِ الأسواق في 196 دولة.',
    sub: 'منصة تداول تجريبي وتعليم مع ذكاء اصطناعي يشرح كل اقتراح. التنفيذ الحقيقي فقط عبر وسطاء مرخّصين.',
    cta: 'افتح منصة التداول التجريبي',
  },
  stats: { countries: 'دولة مدعومة', topics: 'موضوعاً تعليمياً', markets: 'بورصة عالمية', safety: 'طبقة حماية للذكاء الاصطناعي' },
  feat: { advisor: 'اقتراحات بمستوى مستشار مالي', currency: 'محافظ متعددة العملات', education: 'منهج أكاديمية التداول', security: 'معرفتك بالعميل ومكافحة غسل الأموال' },
  countries: {
    title: 'جميع الدول (196)',
    sub: 'إعدادات لكل دولة: اللغات، العملة، قنوات الدفع والبوابات. التنفيذ الحقيقي فقط عبر وسطاء مرخّصين.',
    search: 'ابحث عن دولة…',
    empty: 'لا توجد نتائج مطابقة.',
    col: { name: 'الدولة', code: 'الرمز', languages: 'اللغات', currency: 'العملة', region: 'المنطقة', rails: 'قنوات الدفع', mode: 'النمط', risk: 'المخاطر' },
  },
  portfolio: {
    title: 'المحفظة التجريبية', sub: 'مراكز محاكاة ببيانات تجريبية. ليست أموالاً حقيقية.',
    cash: 'نقداً (دولار)', equity: 'الرصيد', pnl: 'أرباح غير محققة', holdings: 'المراكز', refresh: 'تحديث', empty: 'لا توجد مراكز بعد.', total: 'الإجمالي',
  },
  trade: {
    title: 'منصة تداول تجريبية',
    sub: 'أوامر محاكاة بأسعار تجريبية.',
    instrument: 'الأداة', price: 'السعر', bid: 'عرض شراء', ask: 'عرض بيع', side: 'الاتجاه', buy: 'شراء', sell: 'بيع',
    qty: 'الكمية', type: 'نوع الأمر', market: 'سوقي', limit: 'محدد', limitPrice: 'سعر الحد', submit: 'إرسال أمر تجريبي',
    result: 'تنفيذ تجريبي', fees: 'رسوم', total: 'الإجمالي', rejected: 'مرفوض',
  },
  advisor: {
    title: 'المستشار المالي الذكي (تجريبي)',
    sub: 'يحاكي مكتب بحوث الوساطة: فرضية، حالات صعود/هبوط، مؤشرات، توزيع، مخاطر ومصادر.',
    symbol: 'الأصل', question: 'سؤالك (اختياري)', style: 'نمط المخاطر', styles: { conservative: 'متحفظ', balanced: 'متوازن', growth: 'نمو' },
    ask: 'توليد بطاقة الاستشارة',
    recommendation: 'التوصية', thesis: 'الفرضية', bull: 'حالة الصعود', bear: 'حالة الهبوط', metrics: 'المؤشرات الرئيسية', sizing: 'حجم الاقتراح (تعليمي)', risks: 'ملاحظات المخاطر', sources: 'المصادر', confidence: 'الثقة', refusal: 'مرفوض', demo: 'بيانات تجريبية',
  },
  learn: {
    title: 'تعلّم — أكاديمية التداول',
    sub: 'دروس بلغة مبسطة مع أمثلة وقاموس مصطلحات واختبار.',
    lesson1: 'ما هو التداول؟',
    lesson2: 'الصناديق المتداولة (ETF) في عملية واحدة',
    glossary: 'القاموس', quiz: 'اختبار سريع', quizHint: 'أجب عن الثلاثة لإكمال الدرس.',
    q: {
      q1: 'ما هو أمر الشراء؟',
      q2: 'ماذا يحتوي الصندوق المتداول (ETF)؟',
      q3: 'لماذا تستخدم البورصات أحجام لوت؟',
      a1: 'تعليمات لشراء أصل بسعر السوق الحالي',
      a2: 'سلة من الأوراق المالية',
      a3: 'لتوحيد أحجام التداول والسيولة',
      oa: 'ربح مضمون', ob: 'سلة من الأوراق المالية', oc: 'حصة من شركة واحدة',
    },
    correct: 'صحيح!', wrong: 'ليست دقيقة — راجع الدروس وحاول مجدداً.',
  },
  disclaimer: 'ليست نصيحة مالية — لأغراض تعليمية فقط. الأداء السابق لا يضمن نتائج مستقبلية.',
  footer: { notice: 'جميع الأسعار والاستشارات هنا محاكاة.', research: 'نموذج استشاري تجريبي. الإصدار الإنتاجي يستخدم RAG والضوابط.', risk: 'التداول يحمل مخاطر. استشر مستشاراً مرخّصاً.' },
  back: 'العودة إلى لوحة المعلومات الرئيسية',
  region: { apac: 'آسيا والمحيط الهادئ', emea: 'أوروبا والشرق الأوسط', africa: 'أفريقيا', mena: 'الشرق الأوسط وشمال أفريقيا', americas: 'الأمريكيتان' },
};

const dicts: Record<string, Dict> = { en, ar };

export const APP_LOCALES = ['en', 'ar', 'ms', 'hi', 'zh', 'ja', 'ko', 'pt', 'es', 'fr', 'de'];

// Purpose: Return a dictionary for a locale, falling back to English for
// untranslated locales (mirrors the scaffold getDictionary contract).
export function getDictionary(locale: string): Dict {
  return dicts[locale] ?? en;
}

interface LocaleCtx {
  locale: string;
  dict: Dict;
  setLocale: (l: string) => void;
}

const LocaleContext = createContext<LocaleCtx>({ locale: 'en', dict: en, setLocale: () => {} });

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocale] = useState('en');
  const dict = getDictionary(locale);

  // Purpose: Keep the document direction + lang in sync with the active locale
  // so Arabic flips to full RTL layout.
  useEffect(() => {
    document.documentElement.lang = locale;
    document.documentElement.dir = dict.dir;
  }, [locale, dict.dir]);

  return (
    <LocaleContext.Provider value={{ locale, dict, setLocale }}>
      {children}
    </LocaleContext.Provider>
  );
}

// Purpose: Consume the active dictionary + setter from any TradeWorld page.
export function useDict() {
  return useContext(LocaleContext) as LocaleCtx;
}