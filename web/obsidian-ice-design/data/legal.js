// Texts of oferta.html (offer) and maxfiylik.html (privacy). DRAFT: the owner approves the text; the pages are
// noindex until then. Facts are never written here: {businessName} {ownerForm} {taxId} {address} {phone} are
// filled from GET /api/site-config (settings.legal, edited in the stage 7 admin); missing ones show "[...]".
// Karakalpak is not reviewed by a native speaker yet. Uzbek is in the 2026 alphabet (Ş Ç Ö Ğ).

export const LEGAL_UI = {
  qq: { back: 'Bas betke', updated: 'Redakciya: 2026-12-15 (joybar)', missing: '[...]' },
  uz: { back: 'Bosh sahifaga', updated: 'Tahrir: 2026-12-15 (loyiha)', missing: '[...]' },
  ru: { back: 'На главную', updated: 'Редакция: 2026-12-15 (проект)', missing: '[...]' },
  en: { back: 'Home', updated: 'Version: 2026-12-15 (draft)', missing: '[...]' },
};

export const LEGAL = {
  offer: {
    qq: {
      title: 'Ashıq oferta',
      intro:
        'Bul hújjet {businessName} ({ownerForm}, STIR {taxId}), keyingi orınlarda «Satıwshı», tárepinen saytdaǵı dúkan arqalı ónim satıw shártlerin belgileydi. Saytta buyırtpa berip, Satıp alıwshı usı shártlerdi qabıl etedi.',
      sections: [
        ['Ulıwma qaǵıydalar', ['Oferta Ózbekstan Respublikası Puqaralıq kodeksiniń ashıq oferta haqqındaǵı qaǵıydalarına muwapıq járiyalanadı.', 'Buyırtpa berilgen waqıt shártnama dúzilgen waqıt bolıp esaplanadı.']],
        ['Buyırtpa', ['Satıp alıwshı saytta atın, telefon nomerin hám alıp ketiw yamasa jetkizip beriw usılın kórsetedi. Hár bir buyırtpaǵa nomer beriledi (mısalı JB-00001).', 'Satıwshı buyırtpanı tastıyıqlaw ushın Satıp alıwshı menen telefon arqalı baylanısadı.']],
        ['Baha hám tólem', ['Bahalar saytta swmda kórsetiledi. Aqırǵı summanı buyırtpa waqtında server esaplaydı hám «Raxmet» aynasında kórsetedi.', 'Tólem naq aqsha menen, ónimdi alǵanda ámelge asırıladı.']],
        ['Alıp ketiw hám jetkizip beriw', ['Ónimdi salonnan alıp ketiw múmkin: {address}.', 'Jetkizip beriw bahası hám waqtı Satıp alıwshı menen kelisiledi. Belgilengen summadan asqan birinshi buyırtpada jetkizip beriw biypul.']],
        ['Qaytarıw', ['Ónimdi qaytarıw hám almastırıw «Tutınıwshılardıń huqıqların qorǵaw haqqında»ǵı nızamǵa muwapıq ámelge asırıladı.']],
        ['Baylanıs', ['Satıwshı: {businessName}, {address}, telefon {phone}.']],
      ],
    },
    uz: {
      title: 'Ommaviy oferta',
      intro:
        "Ushbu hujjat {businessName} ({ownerForm}, STIR {taxId}), keyingi örinlarda «Sotuvçi», tomonidan saytdagi dökon orqali tovar sotiş şartlarini belgilaydi. Saytda buyurtma berib, Xaridor ushbu şartlarni qabul qiladi.",
      sections: [
        ['Umumiy qoidalar', ["Oferta Özbekiston Respublikasi Fuqarolik kodeksining ommaviy oferta haqidagi qoidalariga muvofiq e'lon qilinadi.", 'Buyurtma berilgan payt şartnoma tuzilgan payt hisoblanadi.']],
        ['Buyurtma', ['Xaridor saytda ismi, telefon raqami va olib ketiş yoki yetkazib beriş usulini körsatadi. Har bir buyurtmaga raqam beriladi (masalan JB-00001).', 'Sotuvçi buyurtmani tasdiqlaş uçun Xaridor bilan telefon orqali boğlanadi.']],
        ["Narx va tölov", ["Narxlar saytda sömda körsatiladi. Yakuniy summani buyurtma paytida server hisoblaydi va «Rahmat» oynasida körsatadi.", 'Tölov naqd pulda, tovarni olganda amalga oşiriladi.']],
        ["Olib ketiş va yetkazib beriş", ['Tovarni salondan olib ketiş mumkin: {address}.', "Yetkazib beriş narxi va vaqti Xaridor bilan kelişiladi. Belgilangan summadan oşgan birinçi buyurtmada yetkazib beriş bepul."]],
        ['Qaytariş', ["Tovarni qaytariş va almaştiriş «Iste'molçilar huquqlarini himoya qiliş töğrisida»gi qonunga muvofiq amalga oşiriladi."]],
        ['Aloqa', ['Sotuvçi: {businessName}, {address}, telefon {phone}.']],
      ],
    },
    ru: {
      title: 'Публичная оферта',
      intro:
        '{businessName} ({ownerForm}, ИНН {taxId}), далее «Продавец», этим документом устанавливает условия продажи товаров через магазин на сайте. Оформляя заказ на сайте, Покупатель принимает эти условия.',
      sections: [
        ['Общие положения', ['Оферта публикуется в соответствии с положениями Гражданского кодекса Республики Узбекистан о публичной оферте.', 'Моментом заключения договора считается момент оформления заказа.']],
        ['Заказ', ['Покупатель указывает на сайте имя, номер телефона и способ получения: самовывоз или доставка. Каждому заказу присваивается номер (например JB-00001).', 'Для подтверждения заказа Продавец связывается с Покупателем по телефону.']],
        ['Цена и оплата', ['Цены на сайте указаны в сумах. Итоговую сумму при оформлении считает сервер и показывает в окне «Спасибо».', 'Оплата наличными при получении товара.']],
        ['Самовывоз и доставка', ['Товар можно забрать в салоне: {address}.', 'Стоимость и время доставки согласуются с Покупателем. Доставка первого заказа на сумму выше установленной бесплатна.']],
        ['Возврат', ['Возврат и обмен товара производятся в соответствии с Законом «О защите прав потребителей».']],
        ['Контакты', ['Продавец: {businessName}, {address}, телефон {phone}.']],
      ],
    },
    en: {
      title: 'Public offer',
      intro:
        '{businessName} ({ownerForm}, tax ID {taxId}), the "Seller", sets out in this document the terms of selling goods through the shop on this website. By placing an order on the website the Buyer accepts these terms.',
      sections: [
        ['General', ['This offer is published under the public offer provisions of the Civil Code of the Republic of Uzbekistan.', 'The contract is concluded at the moment the order is placed.']],
        ['Orders', ['The Buyer enters a name, a phone number and pickup or delivery. Every order gets a number (for example JB-00001).', 'The Seller calls the Buyer to confirm the order.']],
        ['Price and payment', ['Prices on the website are in UZS. The final total is calculated by the server when the order is placed and shown in the "Thank you" window.', 'Payment is in cash when the goods are received.']],
        ['Pickup and delivery', ['Goods can be picked up at the salon: {address}.', 'Delivery price and time are agreed with the Buyer. Delivery of the first order above the set amount is free.']],
        ['Returns', ['Returns and exchanges follow the Law of the Republic of Uzbekistan "On the protection of consumer rights".']],
        ['Contacts', ['Seller: {businessName}, {address}, phone {phone}.']],
      ],
    },
  },
  privacy: {
    qq: {
      title: 'Qupıyalılıq siyasatı',
      intro:
        '{businessName} saytdaǵı buyırtpa hám kursqa jazılıw formaları arqalı alınǵan jeke maǵlıwmatlardı Ózbekstan Respublikasınıń «Jeke maǵlıwmatlar haqqında»ǵı nızamına muwapıq qayta isleydi.',
      sections: [
        ['Qanday maǵlıwmatlar', ['At, telefon nomeri, jetkizip beriw mánzili (eger tańlansa) hám túsindirme.']],
        ['Ne ushın', ['Buyırtpanı orınlaw, kursqa jazılǵanlar menen baylanısıw hám jetkizip beriwdi kelisiw ushın.', 'Telefon nomeri biypul jetkizip beriw bir ret berilgenin tekseriw ushın da isletiledi.']],
        ['Razılıq', ['Formadaǵı belgini qoyıp, siz maǵlıwmatlarıńızdı usı maqsetlerde qayta islewge razılıq beresiz. Razılıqsız buyırtpa qabıl etilmeydi.']],
        ['Kimge beriledi', ['Maǵlıwmatlar úshinshi tárepke satılmaydı hám berilmeydi, nızamda belgilengen jaǵdaylar bunnan tısqarı.']],
        ['Saqlaw', ['Maǵlıwmatlar qorǵalǵan serverde saqlanadı. Olardı tek salon iyesi hám menejeri kóredi.', 'Sebet quramı hám katalog nusqası tek sizdiń brauzerińizde saqlanadı. Sayt reklama baqlaw quralların isletpeydi.']],
        ['Sizdiń huqıqlarıńız', ['Maǵlıwmatlarıńızdı kóriw, dúzetiw yamasa óshiriw hám razılıqtı qaytarıp alıw ushın {phone} nomerine xabarlasıń.']],
      ],
    },
    uz: {
      title: 'Maxfiylik siyosati',
      intro:
        "{businessName} saytdagi buyurtma va kursga yoziliş formalari orqali olingan şaxsiy ma'lumotlarni Özbekiston Respublikasining «Şaxsga doir ma'lumotlar töğrisida»gi qonuniga muvofiq işlaydi.",
      sections: [
        ["Qanday ma'lumotlar", ['Ism, telefon raqami, yetkazib beriş manzili (agar tanlansa) va izoh.']],
        ['Nima uçun', ['Buyurtmani bajariş, kursga yozilganlar bilan boğlaniş va yetkazib berişni kelişiş uçun.', 'Telefon raqami bepul yetkazib beriş bir marta berilganini tekşiriş uçun ham işlatiladi.']],
        ['Rozilik', ["Formadagi belgini qöyib, siz ma'lumotlaringizni şu maqsadlarda işlaşga rozilik berasiz. Roziliksiz buyurtma qabul qilinmaydi."]],
        ['Kimga beriladi', ["Ma'lumotlar uçinçi şaxslarga sotilmaydi va berilmaydi, qonunda belgilangan hollar bundan mustasno."]],
        ['Saqlaş', ["Ma'lumotlar himoyalangan serverda saqlanadi. Ularni faqat salon egasi va menejeri köradi.", 'Savat tarkibi va katalog nusxasi faqat sizning brauzeringizda saqlanadi. Sayt reklama kuzatuv vositalarini işlatmaydi.']],
        ['Sizning huquqlaringiz', ["Ma'lumotlaringizni köriş, tuzatiş yoki öçiriş va rozilikni qaytarib oliş uçun {phone} raqamiga murojaat qiling."]],
      ],
    },
    ru: {
      title: 'Политика конфиденциальности',
      intro:
        '{businessName} обрабатывает персональные данные, полученные через формы заказа и записи на курс, в соответствии с Законом Республики Узбекистан «О персональных данных».',
      sections: [
        ['Какие данные', ['Имя, номер телефона, адрес доставки (если выбрана доставка) и комментарий.']],
        ['Зачем', ['Чтобы выполнить заказ, связаться с записавшимися на курс и согласовать доставку.', 'Номер телефона также используется, чтобы проверить, что бесплатная доставка дана один раз.']],
        ['Согласие', ['Ставя отметку в форме, вы соглашаетесь на обработку данных для этих целей. Без согласия заказ не принимается.']],
        ['Кому передаются', ['Данные не продаются и не передаются третьим лицам, кроме случаев, предусмотренных законом.']],
        ['Хранение', ['Данные хранятся на защищённом сервере. Их видят только владелец салона и менеджер.', 'Содержимое корзины и копия каталога хранятся только в вашем браузере. Сайт не использует рекламные трекеры.']],
        ['Ваши права', ['Чтобы посмотреть, исправить или удалить свои данные или отозвать согласие, звоните по номеру {phone}.']],
      ],
    },
    en: {
      title: 'Privacy policy',
      intro:
        '{businessName} processes the personal data received through the order and course sign-up forms under the Law of the Republic of Uzbekistan "On personal data".',
      sections: [
        ['What data', ['Name, phone number, delivery address (if delivery is chosen) and comment.']],
        ['Why', ['To fulfil the order, to contact course applicants and to agree on delivery.', 'The phone number is also used to check that free delivery is given only once.']],
        ['Consent', ['By ticking the box in the form you agree to the processing of your data for these purposes. Orders are not accepted without consent.']],
        ['Who receives it', ['The data is not sold or passed to third parties, except where the law requires it.']],
        ['Storage', ['The data is kept on a protected server. Only the salon owner and the manager can see it.', 'The cart contents and a copy of the catalog are kept only in your browser. The website uses no advertising trackers.']],
        ['Your rights', ['To see, correct or delete your data or to withdraw consent, call {phone}.']],
      ],
    },
  },
};
