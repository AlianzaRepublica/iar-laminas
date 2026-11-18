# 📖 Láminas de nuestros sermones · Iglesia Alianza República

> «La palabra de Cristo more en abundancia en vosotros, enseñándoos y exhortándoos unos a otros en toda sabiduría…»
> — Colosenses 3:16 (RV60)

¡Hola! 👋 Qué bueno que llegaste hasta aquí.

Cada domingo, en la **Iglesia Alianza República**, abrimos juntos la Biblia ⛪. Mientras alguien de nuestro equipo predica, en la pantalla van apareciendo las láminas que acompañan el mensaje: el pasaje que estamos leyendo, las ideas principales y esa frase que se nos queda grabada para toda la semana.

Este repositorio nace de una idea sencilla: **que esas láminas no se queden solo en el domingo.** 🙌

## 💡 ¿Para qué es este espacio?

Aquí encontrarás, en PDF, las láminas de los sermones que predicamos en nuestra iglesia: los de cada domingo y, de vez en cuando, los de alguna reunión especial. Son **exactamente lo que se vio en pantalla** 📽️, sin notas del predicador ni bosquejos: solo lo que la congregación tuvo delante.

Las compartimos con la esperanza de que te sirvan para:

- 🔁 **Repasar** el mensaje durante la semana, con calma.
- 📲 **Compartirlo** con alguien que no pudo acompañarnos ese día.
- 👨‍👩‍👧 **Conversarlo** en familia, en tu grupo pequeño o con un amigo, con un cafecito de por medio ☕.
- 📝 **Estudiar** el pasaje un poco más a fondo.

## 🗂️ ¿Cómo encuentro una prédica?

Las láminas están organizadas por año y por mes 📅: entra a la carpeta del año y luego a la del mes en que se predicó.

```
2026/
└── 11 Noviembre 2026/
    └── 20261115-Mi-Vida-y-Mi-Servicio-Aportan-al-Desarrollo-del-Pais-Luis-Solis.pdf
```

Cada archivo lleva la fecha, el título y el nombre de quien predicó (`AAAAMMDD-Titulo-del-Sermon-Predicador.pdf`), así que dentro de cada mes quedan ordenados solitos por fecha. Cada PDF trae una lámina por página, en formato de pantalla (16:9), y se abre rapidito en el celular 📱.

## 🙏 Gracias a nuestro equipo

Cada sermón es fruto de la oración, el estudio y el corazón de quien lo predicó. Gracias a quienes nos comparten la Palabra: Pr. Luis Solís, Pr. Lenin García, Pr. Estuardo Figueroa, Pr. Rommel Salazar, Christopher Montaño, Josué Romero y Jacqueline Hernández… y yo también, de vez en cuando 🙋‍♂️.

Las láminas las preparo yo, Jonathan Proaño, con la ayuda de Claude Code y del skill [/sermon](https://github.com/CafecitoTeologico/ct-skill-sermon), una herramienta que comparto desde Cafecito Teológico ☕ para que preparar las presentaciones de cada semana sea más sencillo.

## 📜 Puedes usarlas, con cariño y atribución

Todo el contenido está bajo la licencia [CC BY-NC-SA 4.0](LICENSE) (Creative Commons Atribución-NoComercial-CompartirIgual 4.0 Internacional); por eso verás un pequeño «CC BY-NC-SA 4.0» en la esquina de cada lámina. En palabras sencillas:

- ✅ **Puedes** descargarlas, compartirlas, proyectarlas en tu iglesia o en tu grupo, y adaptarlas.
- ✍️ **Menciona** a quien predicó, a la Iglesia Alianza República y este repositorio.
- 🚫 **Sin fines comerciales:** no las vendas ni las uses para lucrar.
- 🔄 **Comparte igual:** si las adaptas, compártelas con esta misma licencia.

Una forma de mencionarlas podría ser:

> Láminas del sermón «Mi vida y mi servicio aportan al desarrollo del país», Pr. Luis Solís, Iglesia Alianza República. github.com/AlianzaRepublica/iar-laminas · CC BY-NC-SA 4.0

## 🛠️ Para quienes mantenemos este repo

Cada vez que algo llega a `main`, una GitHub Action arma el catálogo de las láminas (con su portada, que es la primera página de cada PDF) y lo publica para que la web de la iglesia lo muestre. Para que todo salga bien:

- 📛 **El nombre manda.** Cada PDF se llama `AAAAMMDD-Titulo-del-Sermon-Predicador.pdf` y va en la carpeta de su año y mes. De ahí sale la fecha: un PDF sin la fecha al inicio del nombre no se publica.
- 🏷️ **Las fichas van en [`fichas.yml`](fichas.yml).** Ahí se ponen las etiquetas de cada sermón: hasta 3, de la lista que está al inicio del archivo.
- ✨ **Si el PDF salió de /sermon**, ya trae dentro el título, el predicador y el pasaje: su ficha solo necesita las etiquetas.
- 📎 **Si el PDF viene de PowerPoint** u otro programa, su ficha lleva también `titulo`, `predicador` y `pasaje` (y `portada: 2` si la primera lámina no sirve de portada).

Si a un sermón le falta algo, igual se publica con lo que tenga, y el resumen de la Action cuenta qué completar.

## 💬 ¿Preguntas?

Si algo no se ve bien o quieres conversar sobre alguno de estos mensajes, búscanos el domingo en la iglesia 😊. Nos encantará saludarte.

---

Con cariño, desde la Iglesia Alianza República 💙
— Jonathan
