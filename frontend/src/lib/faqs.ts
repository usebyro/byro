import { DEFAULT_FEE_RATE } from "./pricing";

/** The FAQ page's questions. One list, so the page and its search-engine data (FAQ schema) can't drift apart. */
export const FAQS = [
  {
    topic: "about",
    q: "What is Byro?",
    a: "Byro is an events and ticketing platform based in Nigeria. You can find events, get tickets and collect a stamp for each one you attend. Organisers use it to create events, sell tickets, check guests in and get paid.",
  },
  {
    topic: "about",
    q: "What is a Byro stamp?",
    a: "A stamp is a digital keepsake from an event you went to. When you're checked in at the door, the event's stamp is added to your passport on Byro.",
  },
  {
    topic: "tickets",
    q: "How do I transfer a ticket to a friend?",
    a: "Sign in, open the event page and tap Transfer ticket. Enter your friend's name and email. They get an email with a link to accept, and your ticket stops working once you send it. Only events whose organiser allows transfers show this option.",
  },
  {
    topic: "tickets",
    q: "My QR code won't scan at the door",
    a: "Turn your screen brightness all the way up and hold the phone steady a few inches from the scanner. If it still won't scan, show the door staff your ticket ID (it's in your confirmation email). They can find you on the guest list and check you in.",
  },
  {
    topic: "payments",
    q: "How do I pay?",
    a: "Card or bank transfer through Bachs. You don't need a Byro account to buy a ticket.",
  },
  {
    topic: "payments",
    q: "Can I get a refund?",
    a: "Tickets can't be refunded on request. If an organiser cancels an event, you get back the ticket price you paid (Byro's service fee and the payment processing charge aren't refunded). You don't need to ask: we email you when the event is cancelled and again when your refund is sent.",
  },
  {
    topic: "payments",
    q: "When will I receive my refund?",
    a: "Your refund goes back to the card or bank account you paid with. Banks usually show it within 3 to 10 working days. We email you when it has been sent. If it hasn't arrived after 10 working days, write to support@usebyro.com with your ticket ID.",
  },
  {
    topic: "payments",
    q: "Can I get a receipt for my order?",
    a: "Yes. Your confirmation email lists the event, how many tickets you bought and the amount paid. If you need a formal invoice, write to support@usebyro.com with your ticket ID.",
  },
  {
    topic: "account",
    q: "How do I sign in?",
    a: "Enter your email and we'll send you a code, or continue with Google. There's no password to remember.",
  },
  {
    topic: "organisers",
    q: "What does it cost to host on Byro?",
    a: `Free events cost nothing. On paid tickets Byro's standard service fee is ${DEFAULT_FEE_RATE * 100}% of the ticket price, and you choose for each event whether guests pay it at checkout or you cover it. Payment processing is charged separately. See Pricing for a calculator.`,
  },
  {
    topic: "organisers",
    q: "How do I sell tickets on Byro?",
    a: "Sign in, create an event, add the date, place and ticket types, then publish it and share the link. Guests pay by card or bank transfer and get a ticket with a QR code by email. You scan the code at the door and withdraw your sales from Payouts.",
  },
  {
    topic: "organisers",
    q: "How do I get paid?",
    a: "Add your bank account in Payouts, then withdraw your available balance whenever you like. Payouts are processed the same day you request them. If one is rejected, the money goes back into your balance.",
  },
  {
    topic: "organisers",
    q: "How do I check guests in?",
    a: "Open your event in the dashboard and go to Check-in. Scan each guest's QR code with your phone camera, or find them on the guest list. You can add co-hosts who can only check people in.",
  },
  {
    topic: "organisers",
    q: "What happens if I cancel an event?",
    a: "Everyone who paid gets the ticket price back automatically and is told by email. Byro's service fee and the payment processing charge aren't refunded. If you've already withdrawn money from that event, it's taken out of your future ticket sales.",
  },
];

