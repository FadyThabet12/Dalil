import type { Route, Status, ViewMode } from "../types";

export const t = {
  title: "دليل", subtitle: "مساعدك الذكي لاستكشاف المعرفة الموثقة والمصادر العربية",
  badge: "البحث والذكاء الاصطناعي الموثق", headline: "اسأل بالعربية، واحصل على إجابة موثّقة بالمصادر",
  placeholder: "اكتب سؤالك هنا…", ask: "اسأل", asking: "جارٍ البحث…", examples: "جرّب أحد هذه الأسئلة",
  sources: "المصادر", cited: "مُستشهد به", retrieved: "مسترجع", score: "التشابه", showMore: "عرض المزيد", showLess: "عرض أقل",
  helpful: "مفيد", notHelpful: "غير مفيد", thanks: "شكرًا لملاحظتك", newQuestion: "سؤال جديد",
  footer: "تعتمد الإجابات على مجموعة بيانات ArabicRAGB الثابتة فقط • مصادر دقيقة وموثقة",
  rateLimited: "طلبات كثيرة. انتظر قليلًا ثم أعد المحاولة.", unavailable: "الخدمة غير متاحة مؤقتًا.", error: "حدث خطأ غير متوقع. حاول مرة أخرى.",
  network: "تعذّر الاتصال بالخادم. تحقق من اتصالك ثم أعد المحاولة.", timeout: "استغرق الطلب وقتًا طويلًا. حاول مرة أخرى.",
  cached: "من الذاكرة المؤقتة", seconds: "ث", privacyMasked: "تم إخفاء بيانات شخصية من سؤالك قبل المعالجة.",
  mic: "إدخال صوتي", micStop: "إيقاف الإدخال الصوتي", micHint: "يعتمد الإدخال الصوتي على خدمة التعرف في متصفحك",
  darkMode: "الوضع الداكن", mainNav: "التنقل الرئيسي", viewMode: "طريقة عرض النتيجة", showSources: "عرض المصادر",
  hideSources: "إخفاء المصادر", analysisSummary: (n: number, c: number) => `${n} مصادر مسترجعة، منها ${c} مستشهد بها في الإجابة`,
  back: "العودة إلى السؤال",
};

export const nav: { route: Route; label: string }[] = [
  { route: "home", label: "الرئيسية" }, { route: "about", label: "حول دليل" },
  { route: "sources", label: "المصادر الموثقة" }, { route: "features", label: "الميزات" },
];

export const modes: { id: ViewMode; label: string; hint: string }[] = [
  { id: "verified", label: "بحث موثق", hint: "الإجابة مع الاستشهادات والمصادر" },
  { id: "analysis", label: "تحليل مصادر", hint: "كل المصادر مفتوحة مع درجة التشابه" },
  { id: "summary", label: "ملخص سريع", hint: "الإجابة فقط، والمصادر عند الطلب" },
];

export const statusInfo: Record<Status, { label: string; tone: string }> = {
  answered: { label: "إجابة موثّقة بالمصادر", tone: "teal" },
  out_of_scope: { label: "خارج نطاق البيانات", tone: "gold" },
  insufficient_evidence: { label: "الأدلة غير كافية", tone: "gold" },
  unsafe: { label: "طلب غير مسموح", tone: "danger" },
};
