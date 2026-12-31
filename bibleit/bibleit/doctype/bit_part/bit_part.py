# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

from frappe.model.document import Document


class BitPart(Document):
	"""One chapter of a work, with a name such as kjv/JHN.3, or an article or a topic, such as
	tyndale-notes/article.BiblicalMarriage and openbible-topics/article.anger."""
