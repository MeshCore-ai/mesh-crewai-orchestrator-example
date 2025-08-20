"""Mesh SDK LLM wrapper for CrewAI/LangChain compatibility."""

import logging
from typing import Any, Dict, List, Optional, Iterator, AsyncIterator, Union
from langchain.llms.base import LLM
from langchain.schema import LLMResult, Generation
from langchain.callbacks.manager import CallbackManagerForLLMRun, AsyncCallbackManagerForLLMRun
from pydantic import Field

from mesh_sdk import MeshClient
from mesh_sdk.models import Agent


logger = logging.getLogger(__name__)


class MeshLLM(LLM):
    """LangChain-compatible LLM wrapper for Mesh SDK."""
    
    mesh_client: MeshClient = Field(..., exclude=True)
    model_id: str = Field(...)
    model_name: str = Field(default="")
    temperature: float = Field(default=0.1)
    max_tokens: int = Field(default=1000)
    
    class Config:
        """Pydantic config."""
        arbitrary_types_allowed = True
    
    def __init__(self, mesh_client: MeshClient, model_id: str = None, **kwargs):
        """Initialize Mesh LLM wrapper."""
        
        # Get available LLMs from Mesh
        llms = mesh_client.list_llms()
        
        if not llms:
            raise ValueError("No LLMs available in Mesh platform")
        
        # Use specified model or first available
        if model_id:
            selected_llm = next((llm for llm in llms if llm.id == model_id), None)
            if not selected_llm:
                logger.warning(f"Model {model_id} not found, using first available: {llms[0].name}")
                selected_llm = llms[0]
        else:
            selected_llm = llms[0]
        
        super().__init__(
            mesh_client=mesh_client,
            model_id=selected_llm.id,
            model_name=selected_llm.name,
            **kwargs
        )
        
        logger.info(f"✅ Initialized Mesh LLM: {self.model_name} ({self.model_id})")
    
    @property
    def _llm_type(self) -> str:
        """Return type of LLM."""
        return "mesh_llm"
    
    def _call(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> str:
        """Call the Mesh LLM."""
        
        # Prepare messages for chat completion
        messages = [{"role": "user", "content": prompt}]
        
        try:
            # Use Mesh SDK chat completions
            response = self.mesh_client.chat_completions(
                model=self.model_id,
                messages=messages,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                stop=stop,
                stream=False
            )
            
            if response.choices and len(response.choices) > 0:
                return response.choices[0].message.content
            else:
                return ""
                
        except Exception as e:
            logger.error(f"Mesh LLM call failed: {e}")
            raise
    
    async def _acall(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[AsyncCallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> str:
        """Async call to Mesh LLM."""
        
        # For now, use sync implementation
        # In future, could use AsyncMeshClient if available
        return self._call(prompt, stop, None, **kwargs)
    
    def _generate(
        self,
        prompts: List[str],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> LLMResult:
        """Generate responses for multiple prompts."""
        
        generations = []
        
        for prompt in prompts:
            try:
                response_text = self._call(prompt, stop, run_manager, **kwargs)
                generations.append([Generation(text=response_text)])
            except Exception as e:
                logger.error(f"Generation failed for prompt: {e}")
                generations.append([Generation(text="")])
        
        return LLMResult(generations=generations)
    
    def _stream(
        self,
        prompt: str,
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> Iterator[str]:
        """Stream response from Mesh LLM."""
        
        messages = [{"role": "user", "content": prompt}]
        
        try:
            # Use streaming chat completions
            for chunk in self.mesh_client.chat_completions(
                model=self.model_id,
                messages=messages,
                temperature=kwargs.get("temperature", self.temperature),
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                stop=stop,
                stream=True
            ):
                if chunk.choices and len(chunk.choices) > 0:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        if run_manager:
                            run_manager.on_llm_new_token(delta.content)
                        yield delta.content
                        
        except Exception as e:
            logger.error(f"Mesh LLM streaming failed: {e}")
            raise
    
    def get_available_models(self) -> List[Dict[str, str]]:
        """Get list of available Mesh LLMs."""
        
        llms = self.mesh_client.list_llms()
        return [
            {
                "id": llm.id,
                "name": llm.name,
                "description": llm.description or "Mesh LLM"
            }
            for llm in llms
        ]
    
    def switch_model(self, model_id: str) -> bool:
        """Switch to a different Mesh LLM model."""
        
        llms = self.mesh_client.list_llms()
        target_llm = next((llm for llm in llms if llm.id == model_id), None)
        
        if target_llm:
            self.model_id = target_llm.id
            self.model_name = target_llm.name
            logger.info(f"✅ Switched to model: {self.model_name} ({self.model_id})")
            return True
        else:
            logger.warning(f"Model {model_id} not found")
            return False


def create_mesh_llm(mesh_client: MeshClient, model_preference: Optional[str] = None, **kwargs) -> MeshLLM:
    """Factory function to create Mesh LLM with smart model selection."""
    
    llms = mesh_client.list_llms()
    
    if not llms:
        raise ValueError("No LLMs available in Mesh platform")
    
    # Smart model selection based on preferences
    selected_model = None
    
    if model_preference:
        # Try exact match first
        selected_model = next((llm for llm in llms if llm.id == model_preference), None)
        
        # Try partial match in name
        if not selected_model:
            model_pref_lower = model_preference.lower()
            selected_model = next(
                (llm for llm in llms if model_pref_lower in llm.name.lower()), 
                None
            )
    
    # Fallback to best available model
    if not selected_model:
        # Prefer GPT-4 if available, then GPT-3.5, then any model
        for preferred in ["gpt-4", "gpt-3.5", "claude"]:
            selected_model = next(
                (llm for llm in llms if preferred in llm.name.lower()), 
                None
            )
            if selected_model:
                break
        
        # Ultimate fallback: first model
        if not selected_model:
            selected_model = llms[0]
    
    logger.info(f"🎯 Selected Mesh LLM: {selected_model.name} ({selected_model.id})")
    
    return MeshLLM(
        mesh_client=mesh_client,
        model_id=selected_model.id,
        **kwargs
    )


def get_best_mesh_llm_for_task(mesh_client: MeshClient, task_type: str = "general") -> MeshLLM:
    """Get the best Mesh LLM for a specific task type."""
    
    task_preferences = {
        "general": ["gpt-4", "gpt-3.5-turbo", "claude"],
        "creative": ["gpt-4", "claude", "gpt-3.5"],
        "analytical": ["gpt-4", "claude-3", "gpt-3.5"],
        "coding": ["gpt-4", "claude", "codex"],
        "research": ["gpt-4", "claude-3", "gpt-3.5"]
    }
    
    preferences = task_preferences.get(task_type, task_preferences["general"])
    
    llms = mesh_client.list_llms()
    
    # Try to find best model based on task preferences
    for preference in preferences:
        matching_llm = next(
            (llm for llm in llms if preference in llm.name.lower()),
            None
        )
        if matching_llm:
            return MeshLLM(
                mesh_client=mesh_client,
                model_id=matching_llm.id,
                temperature=0.1 if task_type == "analytical" else 0.3
            )
    
    # Fallback to first available
    return MeshLLM(mesh_client=mesh_client, model_id=llms[0].id)