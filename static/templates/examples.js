// 示例模板 — 此文件会推送到 GitHub，供其他用户参考
// 自用模板请放在 formal.js（已被 .gitignore 排除）
const TEMPLATE_friendly = {
  subject: "友好问候",
  body: `
      <p style="font-family: KaiTi, 'Times New Roman', cursive; font-size: 16px; line-height: 1.6;">亲爱的 %TO_NAME%：</p>
      <p style="font-family: KaiTi, 'Times New Roman', cursive; font-size: 16px; line-height: 1.6; margin-top: 20px;">你好！</p>
      <p style="font-family: KaiTi, 'Times New Roman', cursive; font-size: 16px; line-height: 1.6; margin-top: 15px;">最近怎么样？这里是邮件的主要内容，轻松友好的语气。</p>
      <p style="font-family: KaiTi, 'Times New Roman', cursive; font-size: 16px; line-height: 1.6; margin-top: 15px;">期待你的回复！</p>
      <p style="font-family: KaiTi, 'Times New Roman', cursive; font-size: 16px; line-height: 1.6; margin-top: 30px;">祝好</p>
      <p style="font-family: KaiTi, 'Times New Roman', cursive; font-size: 16px; line-height: 1.6; margin-top: 10px;">朋友</p>
      <p style="font-family: KaiTi, 'Times New Roman', cursive; font-size: 16px; line-height: 1.6; margin-top: 20px;">${new Date().toLocaleDateString()}</p>
    `
};

const TEMPLATE_notification = {
  subject: "重要通知",
  body: `
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5;">尊敬的 %TO_NAME%：</p>
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5; margin-top: 20px;">这是一条重要通知，请仔细阅读。</p>
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5; margin-top: 15px; font-weight: bold;">通知内容：</p>
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5; margin-top: 10px;">这里是通知的具体内容，请根据实际情况修改。</p>
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5; margin-top: 20px;">如有疑问，请联系我们。</p>
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5; margin-top: 30px;">此致</p>
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5; margin-top: 10px;">通知方</p>
      <p style="font-family: 'Times New Roman', Arial, sans-serif; font-size: 15px; line-height: 1.5; margin-top: 20px;">${new Date().toLocaleDateString()}</p>
    `
};
