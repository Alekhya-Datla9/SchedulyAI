CATALOG = [
('Data Structures','GeeksforGeeks – DSA','https://www.geeksforgeeks.org/dsa/','Algorithms and data structures tutorials'),
('Data Structures','VisuAlgo','https://visualgo.net/en','Interactive algorithm visualisations'),
('Python','W3Schools Python','https://www.w3schools.com/python/','Beginner tutorials and exercises'),
('Python','Python official tutorial','https://docs.python.org/3/tutorial/','Official Python learning guide'),
('Web Development','freeCodeCamp','https://www.freecodecamp.org/learn/','Hands-on coding curriculum'),
('Web Development','MDN Web Docs','https://developer.mozilla.org/en-US/docs/Learn_web_development','Web development learning path'),
('AI & Machine Learning','Google ML Crash Course','https://developers.google.com/machine-learning/crash-course','Machine learning concepts and exercises'),
('AI & Machine Learning','Hugging Face LLM Course','https://huggingface.co/learn/llm-course','Generative AI and language models'),
('Mathematics','Khan Academy','https://www.khanacademy.org/math','Mathematics lessons and practice'),
('SQL','W3Schools SQL','https://www.w3schools.com/sql/','SQL tutorials and examples'),
('Professional Skills','Microsoft Learn','https://learn.microsoft.com/en-us/training/','Free technical learning modules'),
('Professional Skills','NPTEL','https://nptel.ac.in/courses','Free course learning; certification may cost extra')]
def search_resources(subject='',topic='',resource_type='All'):
    return [dict(subject=s,title=t,url=u,description=d) for s,t,u,d in CATALOG if subject in ('','All') or subject.lower() in s.lower()]
