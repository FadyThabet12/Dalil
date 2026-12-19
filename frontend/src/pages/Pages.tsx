import type { ReactNode } from "react";
import { href } from "../hooks/useRoute";
import { t } from "../utils/i18n";
import { Logo } from "../components/Logo";

function Page({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mx-auto w-full max-w-3xl space-y-6 px-4 pb-16 pt-10">
      <div className="flex justify-center"><Logo compact /></div>
      <h1 className="text-center text-3xl font-bold">{title}</h1>
      <div className="glass space-y-4 rounded-3xl p-6 leading-9 text-ink/90 sm:p-8">{children}</div>
      <p className="text-center"><a className="text-brand underline" href={href("home")}>{t.back}</a></p>
    </section>
  );
}

export const About = () => (
  <Page title="حول دليل">
    <p>دليل مساعد عربي للأسئلة والأجوبة. تسأل بالفصحى أو بلهجتك، فيبحث في مقاطع نصية من مجموعة بيانات <span dir="ltr">ArabicRAGB</span> الثابتة، ثم يكتب إجابة قصيرة مبنية على ما وجده فقط.</p>
    <p>لا يوجد تسجيل دخول ولا رفع ملفات: صندوق سؤال واحد وإجابة مع مصادرها.</p>
    <p>إذا لم تكن المعلومة في البيانات، يخبرك دليل بذلك بدل أن يخمّن.</p>
  </Page>
);

export const Sources = () => (
  <Page title="المصادر الموثقة">
    <p>تظهر بجانب كل إجابة المقاطع التي اعتمدت عليها. اضغط على رمز مثل <span dir="ltr" className="rounded-md bg-[var(--blue-soft)] px-1.5 text-xs font-bold text-brand">S1</span> داخل الإجابة لتنتقل إلى المقطع نفسه.</p>
    <p>يُميَّز المقطع <strong>المُستشهد به</strong> (استُخدم فعلًا في الإجابة) عن المقطع <strong>المسترجع</strong> (عُثر عليه لكنه لم يُستخدم).</p>
    <p>يعرض دليل عنوان المقطع وتصنيفه ورابطه فقط إذا كانت هذه الحقول موجودة في مجموعة البيانات. وتُحذف أي إحالة لا تقابل مقطعًا مسترجعًا فعلًا.</p>
  </Page>
);

export const Features = () => (
  <Page title="الميزات">
    <ul className="list-disc space-y-3 pe-0 ps-6">
      <li><strong>أسئلة بالفصحى واللهجات:</strong> لا تُعاد كتابة كلمات اللهجة، وتُطبَّع الأسئلة بالطريقة نفسها التي طُبِّعت بها المقاطع.</li>
      <li><strong>بحث هجين:</strong> تشابه المعنى مع مطابقة الكلمات، ثم دمج النتيجتين.</li>
      <li><strong>إحالات يمكن التحقق منها:</strong> كل جملة تُختم برمز مصدرها، وتُحذف الجمل غير المدعومة بالمقاطع.</li>
      <li><strong>رفض صريح:</strong> عند خروج السؤال عن البيانات أو ضعف الأدلة تظهر رسالة واضحة بحالة مختلفة عن الإجابة.</li>
      <li><strong>خصوصية:</strong> تُخفى البيانات الشخصية الشائعة من السؤال قبل معالجته، ولا يُحفظ نص الأسئلة في السجلات.</li>
      <li><strong>وضع داكن وتصميم متجاوب</strong> يعملان على الهاتف وسطح المكتب.</li>
    </ul>
  </Page>
);
