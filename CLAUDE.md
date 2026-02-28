This repository explores a agent world building capabilities through the story of Sophie's World. 
A Creator Agent (in /backend/agent_factory/creator_agent.py) has the capability to create other agents, 
see the state of the world, chat with agents and destroy agents. 

These sub agents act as characters that the creator agent can influence but have their own capabilities to 
talk to each other. 

The goal is to start the program and let it run for a period of time and see if the creator agent 
can intelligently facillidate the growth of a story with the agents that tells this history of philosophy 
to the 14 year old girl persona agent. 

Technical Details: 
* This is an experiment repository to learn about agent interactions and systems 
* I am curious how I should handle concurrency with agents messaging
* There are open questions on how to store dialogue between agents and have the creator agent "listen" 
to other agent conversations. I will need to figure out how to store conversations as agent "memory" 
they can retrieve. Any suggestions are welcome. A pub sub system? A polling for the state of stored
dialogues? 
* I also need help creating a fronend to display this evolving world such that one can see: 
  - what the creator is thinking and the tools it is calling
  - what each agent is saying to the other agents 
  Should I use a agent orchestration framework like langchain? Or is openAI Agents SDK enough? 
* Follow-ups include adding observability and tracing, especially to llm calls 